from dataclasses import dataclass
from posixpath import basename, join
from secrets import token_bytes
from typing import TYPE_CHECKING

from patchpanel.cli.linux.state import Directory, File, ShellState
from patchpanel.core.events import PortRef
from patchpanel.network.iptables import Chain, Verdict
from patchpanel.packets.frame import EthernetFrame, L3Payload, TcpFlag, TcpSegment
from patchpanel.packets.remote_access import RemoteProtocol, SessionData

if TYPE_CHECKING:
    from patchpanel.cli.linux.ssh import Login


@dataclass(frozen=True)
class Transfer:
    upload: bool
    source: str
    destination: str

    @classmethod
    def parse(cls, args: list[str]) -> tuple[str, "Transfer"]:
        if len(args) != 2 or any(not arg or arg.startswith("-") for arg in args):
            raise ValueError("Expected scp source destination")
        endpoints = [arg.partition(":") for arg in args]
        remote = [i for i, (host, colon, _) in enumerate(endpoints) if colon and host and "/" not in host]
        if len(remote) != 1:
            raise ValueError("Expected one remote endpoint")
        index = remote[0]
        host, _, path = endpoints[index]
        paths = args.copy()
        paths[index] = path or "."
        return host, cls(index == 1, *paths)

    def copy(self, login: "Login", remote: ShellState) -> None:
        sender, receiver = (login.client, remote) if self.upload else (remote, login.client)
        src, dst = (login.client_port, login.server_port) if self.upload else (login.server_port, login.client_port)
        source = sender.lookup(self.source)
        if not isinstance(source, File):
            raise ValueError("Source is not a regular file")
        path = self.destination
        try:
            if isinstance(receiver.lookup(path), Directory):
                path = join(path, basename(self.source))
        except FileNotFoundError:
            pass
        sport, dport = (49152, 22) if self.upload else (22, 49152)
        size = len(source.content.encode())
        for offset in range(0, max(1, size), 1024):
            payload = SessionData(RemoteProtocol.SSH, token_bytes(min(size - offset, 1024) + 16))
            tcp = TcpSegment(sport, dport, payload, sequence=offset % (1 << 32), flags=TcpFlag.PSH | TcpFlag.ACK)
            snic, _ = sender.interfaces[src]
            dnic, _ = receiver.interfaces[dst]
            if not all(n.address and n.interface.admin_up and n.interface.link_up for n in (snic, dnic)):
                raise ValueError("Connection lost")
            ip = L3Payload(snic.address, dnic.address, 6, tcp)
            frame = EthernetFrame(snic.mac, dnic.mac, 0x0800, ip)
            if sender.iptables.evaluate(Chain.OUTPUT, ip) != Verdict.ACCEPT:
                raise ValueError("Transfer blocked")
            sender.captures[src].record(PortRef(sender.hostname, src), frame)
            if sender.captures[src] is not receiver.captures[dst]:
                receiver.captures[dst].record(PortRef(receiver.hostname, dst), frame)
            if receiver.iptables.evaluate(Chain.INPUT, ip) != Verdict.ACCEPT:
                raise ValueError("Transfer blocked")
        receiver.output_file(path).content = source.content
