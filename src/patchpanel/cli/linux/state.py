from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from secrets import token_hex
from ipaddress import IPv4Address, IPv4Network
from typing import Literal

from patchpanel.siem.edr import EndpointAgent
from patchpanel.cli.linux.cron import Cron
from patchpanel.core.clock import SimClock
from patchpanel.cli.linux.web import WebEndpoint
from patchpanel.packets.http_tls import Certificate
from patchpanel.ad.auth import AuthenticationService, AuthTicket
from patchpanel.ad.domain import PasswordHash
from patchpanel.ad.permissions import ResourcePermissions
from patchpanel.core.events import EventBus, PortRef
from patchpanel.network.iptables import Chain, IpTables, Verdict, rejection
from patchpanel.network.ufw import Ufw
from patchpanel.network.host import HostNic
from patchpanel.packets.arp import ArpRequest
from patchpanel.packets.capture import CaptureBuffer
from patchpanel.packets.frame import EthernetFrame, L3Payload


@dataclass(frozen=True)
class ListeningSocket:
    protocol: Literal["tcp", "udp"]
    address: IPv4Address
    port: int
    process: str
    pid: int

    def __post_init__(self) -> None:
        if self.protocol not in ("tcp", "udp") or not 0 <= self.port <= 65535 or self.pid <= 0:
            raise ValueError("Invalid listening socket")


@dataclass
class File:
    content: str = ""
    mode: int = 0o644


@dataclass
class Service:
    description: str
    active: bool = False
    listeners: tuple[ListeningSocket, ...] = ()


@dataclass(frozen=True)
class JournalEntry:
    unit: str
    message: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(UTC))


def service_unit(name: str) -> str:
    return name if name.endswith(".service") else f"{name}.service"


@dataclass
class Directory:
    entries: dict[str, Directory | File] = field(default_factory=dict)
    mode: int = 0o755


class ShellState:
    def __init__(self, user: str, hostname: str, *, sudo_allowed: bool = True, password: str | None = None,
                 clock: SimClock | None = None, events: EventBus | None = None) -> None:
        if not user or user in (".", "..") or "/" in user or "\x00" in user:
            raise ValueError("User must be a valid home directory name")
        self.events = events
        self.cron = Cron(clock if clock is not None else SimClock())
        self.login_user = user
        self.ssh_password = PasswordHash.from_password(password) if password is not None else None
        self.ssh_host_key = "ssh-sim " + token_hex(32)
        self.sudo_allowed = sudo_allowed
        self.user = user
        self.hostname = hostname
        self.edr = EndpointAgent(self)
        self.iptables = IpTables()
        self.ufw = Ufw(self.iptables)
        self.ip_forward = False
        self._links: dict[str, Callable[[EthernetFrame], EthernetFrame | None]] = {}
        self.interfaces: dict[str, tuple[HostNic, int]] = {}
        self.web_endpoints: dict[tuple[str, int], WebEndpoint] = {}
        self.trusted_certificates: set[Certificate] = set()
        self.visible_peers: list[ShellState] = []
        self.directory: AuthenticationService | None = None
        self._directory_sessions: dict[tuple[AuthenticationService, str], AuthTicket] = {}
        self.server_permissions: ResourcePermissions | None = None
        self.smb_shares: dict[str, Directory] = {}
        self.wpa_profiles: dict[str, dict[str, str]] = {}
        self.wpa_connected: set[str] = set()
        self.captures: dict[str, CaptureBuffer] = {}
        self.exchanges: dict[str, Callable[[EthernetFrame], EthernetFrame | None]] = {}
        self.dns_servers: tuple[IPv4Address, ...] = ()
        self.listeners: list[ListeningSocket] = []
        self.services = {"systemd-journald.service": Service("Journal Service", active=True)}
        self.services["sshd.service"] = Service("Secure Shell server", listeners=(
            ListeningSocket("tcp", IPv4Address(0), 22, "sshd", 22),
        ))
        self.journal: list[JournalEntry] = []
        self.root = Directory({
            "etc": Directory({"hostname": File(hostname + "\n"), "wpa_supplicant.conf": File(mode=0o600)}),
            "home": Directory({user: Directory()} if user != "root" else {}),
            "root": Directory(mode=0o700),
            "tmp": Directory(mode=0o1777),
            "usr": Directory({"share": Directory({"wordlists": Directory({
                "sample.txt": File("alder\nbirch\ncedar\n"),
            })})}),
            "var": Directory({"log": Directory()}),
        })
        home = "/root" if user == "root" else f"/home/{user}"
        self.login_home = home
        self._cwd = home
        self.env = {"HOME": home, "USER": user, "HOSTNAME": hostname, "PWD": home, "PATH": "/usr/bin:/bin"}

    @property
    def cwd(self) -> str:
        return self._cwd

    @property
    def has_directory_session(self) -> bool:
        if self.directory is None:
            return False
        ticket = self._directory_sessions.get((self.directory, self.user.casefold()))
        return ticket is not None and self.directory.session_user(ticket.token) is not None

    @property
    def directory_ticket(self) -> AuthTicket | None:
        directory = self.directory
        if directory is None:
            return None
        key = directory, self.user.casefold()
        ticket = self._directory_sessions.get(key)
        if ticket is not None and directory.validate(ticket.token) is None:
            del self._directory_sessions[key]
            return None
        return ticket

    @directory_ticket.setter
    def directory_ticket(self, ticket: AuthTicket | None) -> None:
        directory = self.directory
        if directory is None:
            if ticket is not None:
                raise ValueError("A directory session requires a connected directory")
            return
        key = directory, self.user.casefold()
        if ticket is None:
            self._directory_sessions.pop(key, None)
            return
        account = directory.validate(ticket.token)
        if account is None or account.name.casefold() != key[1]:
            raise ValueError("Directory ticket does not belong to the current account")
        self._directory_sessions[key] = ticket

    def reachable_peers(self) -> Iterator[ShellState]:
        if not self.edr.isolated:
            yield from (peer for peer in self.visible_peers if not peer.edr.isolated)

    def web_endpoint(self, host: str, port: int) -> WebEndpoint:
        for peer in (self, *self.reachable_peers()):
            endpoint = peer.web_endpoints.get((host.lower(), port))
            if endpoint is not None and endpoint.available():
                return endpoint
        raise ValueError("Web endpoint is unavailable")

    def active_listeners(self) -> Iterator[ListeningSocket]:
        yield from self.listeners
        for service in self.services.values():
            if service.active:
                yield from service.listeners

    def attach_interface(
        self, host: HostNic, prefix_length: int, exchange: Callable[[EthernetFrame], EthernetFrame | None] | None = None
    ) -> None:
        if not 0 <= prefix_length <= 32:
            raise ValueError("IPv4 prefix length must be between 0 and 32")
        self.wpa_profiles.pop(host.interface.id, None)
        self.wpa_connected.discard(host.interface.id)
        if self.edr.isolated:
            host.interface.admin_up = False
        self.interfaces[host.interface.id] = (host, prefix_length)
        host.iptables = self.iptables
        host.transit = lambda frame: self._forward(host, frame)
        port = PortRef(self.hostname, host.interface.id)
        capture = CaptureBuffer(256)
        capture.attach(port)
        self.captures[host.interface.id] = capture
        if exchange is None:
            self.exchanges.pop(host.interface.id, None)
            self._links.pop(host.interface.id, None)
        else:
            def captured_exchange(frame: EthernetFrame) -> EthernetFrame | None:
                if self.edr.isolated:
                    return None
                capture.record(port, frame)
                reply = exchange(frame)
                if reply is not None:
                    capture.record(port, reply)
                return reply

            self._links[host.interface.id] = captured_exchange

            def local_exchange(frame: EthernetFrame) -> EthernetFrame | None:
                verdict = self.iptables.inspect(Chain.OUTPUT, frame)
                if verdict != Verdict.ACCEPT:
                    return rejection(frame, host.address) if verdict == Verdict.REJECT else None
                reply = captured_exchange(frame)
                if reply:
                    verdict = self.iptables.inspect(Chain.INPUT, reply)
                    if verdict == Verdict.REJECT and (error := rejection(reply, host.address)):
                        captured_exchange(error)
                    if verdict != Verdict.ACCEPT:
                        return None
                return reply

            self.exchanges[host.interface.id] = local_exchange

    def _forward(self, ingress: HostNic, frame: EthernetFrame) -> EthernetFrame | None:
        packet = frame.payload
        if not self.ip_forward or not isinstance(packet, L3Payload) or packet.ttl <= 1:
            return None
        routes = sorted(self.interfaces.values(), key=lambda route: route[1], reverse=True)
        for host, prefix in routes:
            if host is ingress or not host.address or not host.interface.admin_up or not host.interface.link_up:
                continue
            if packet.destination_ip not in IPv4Network((host.address, prefix), strict=False):
                continue
            verdict = self.iptables.evaluate(Chain.FORWARD, packet)
            if verdict != Verdict.ACCEPT:
                return rejection(frame, ingress.address) if verdict == Verdict.REJECT else None
            exchange = self._links.get(host.interface.id)
            if not exchange:
                return None
            if packet.destination_ip not in host.arp_cache:
                request = ArpRequest(host.address, host.mac, packet.destination_ip)
                answer = exchange(EthernetFrame(host.mac, "ff:ff:ff:ff:ff:ff", 0x0806, request))
                if answer:
                    host.receive(answer)
            mac = host.arp_cache.get(packet.destination_ip)
            if not mac:
                return None
            reply = exchange(EthernetFrame(host.mac, mac, 0x0800, replace(packet, ttl=packet.ttl - 1)))
            if reply and isinstance(reply.payload, L3Payload) and reply.payload.ttl > 1:
                if self.iptables.evaluate(Chain.FORWARD, reply.payload) == Verdict.ACCEPT:
                    return EthernetFrame(ingress.mac, frame.source_mac, 0x0800, replace(reply.payload, ttl=reply.payload.ttl - 1))
            return None
        return None

    def _resolve(self, path: str) -> tuple[str, Directory | File]:
        if not path:
            raise FileNotFoundError(path)
        if path == "~" or path.startswith("~/"):
            path = self.env.get("HOME", self.login_home) + path[1:]
        absolute = path if path.startswith("/") else f"{self.cwd}/{path}"
        names: list[str] = []
        nodes: list[Directory | File] = [self.root]
        for name in absolute.split("/")[1:]:
            parent = nodes[-1]
            if not isinstance(parent, Directory):
                raise NotADirectoryError("/" + "/".join(names))
            if name in ("", "."):
                continue
            if name == "..":
                if names:
                    names.pop()
                    nodes.pop()
                continue
            if name not in parent.entries:
                raise FileNotFoundError(path)
            names.append(name)
            nodes.append(parent.entries[name])
        return "/" + "/".join(names), nodes[-1]

    def lookup(self, path: str) -> Directory | File:
        return self._resolve(path)[1]

    def output_file(self, path: str) -> File:
        parent_path, slash, name = path.rpartition("/")
        parent = self.lookup(parent_path or ("/" if slash else "."))
        if not isinstance(parent, Directory):
            raise NotADirectoryError(path)
        if name in ("", ".", ".."):
            raise IsADirectoryError(path)
        node = parent.entries.get(name)
        if node is None:
            node = parent.entries[name] = File()
        if not isinstance(node, File):
            raise IsADirectoryError(path)
        return node

    def change_directory(self, path: str) -> None:
        target, node = self._resolve(path)
        if not isinstance(node, Directory):
            raise NotADirectoryError(path)
        self.env["OLDPWD"] = self.cwd
        self._cwd = self.env["PWD"] = target
