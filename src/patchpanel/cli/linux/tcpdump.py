from collections import deque
from collections.abc import Callable
from ipaddress import IPv4Address

from patchpanel.cli.linux.parser import Command, CommandResult
from patchpanel.cli.linux.state import ShellState
from patchpanel.packets.arp import ArpReply, ArpRequest
from patchpanel.packets.filter import PacketFilter
from patchpanel.packets.frame import EthernetFrame, L3Payload, L4Payload


_PROTOCOLS = {"ip": "ipv4", "ethernet": "ethernet", "arp": "arp", "icmp": "icmp", "udp": "udp",
              "tcp": "tcp", "dns": "dns", "dhcp": "dhcp", "radius": "radius", "eapol": "eapol"}


def _predicate(words: deque[str]) -> Callable[[EthernetFrame], bool]:
    token = words.popleft()
    if token in _PROTOCOLS:
        return PacketFilter(protocol=_PROTOCOLS[token]).matches
    if token == "vlan":
        vlan = int(words.popleft())
        if not 0 <= vlan <= 4094:
            raise ValueError("invalid VLAN ID")
        return PacketFilter(vlan_id=vlan).matches

    direction = token if token in ("src", "dst") else None
    if direction:
        token = words.popleft()
    if token == "host":
        address = IPv4Address(words.popleft())
        src = PacketFilter(source_ip=address)
        dst = PacketFilter(destination_ip=address)
        if direction == "src":
            return src.matches
        if direction == "dst":
            return dst.matches
        return lambda frame: src.matches(frame) or dst.matches(frame)
    if token == "port":
        port = int(words.popleft())
        if not 0 <= port <= 65535:
            raise ValueError("invalid transport port")

        def matches_port(frame: EthernetFrame) -> bool:
            ip = frame.payload
            if frame.ethertype != 0x0800 or not isinstance(ip, L3Payload) or ip.protocol not in (6, 17):
                return False
            transport = ip.payload
            return isinstance(transport, L4Payload) and (
                (direction != "dst" and transport.source_port == port)
                or (direction != "src" and transport.destination_port == port)
            )

        return matches_port
    raise ValueError(f"unsupported filter: {token}")


def _summary(frame: EthernetFrame) -> str:
    payload = frame.payload
    prefix = f"vlan {frame.vlan_id}, " if frame.vlan_id is not None else ""
    if frame.ethertype == 0x0806 and isinstance(payload, (ArpRequest, ArpReply)):
        if isinstance(payload, ArpRequest):
            return f"{prefix}ARP, Request who-has {payload.target_ip} tell {payload.sender_ip}"
        return f"{prefix}ARP, Reply {payload.sender_ip} is-at {payload.sender_mac}"
    if frame.ethertype == 0x0800 and isinstance(payload, L3Payload):
        src, dst = str(payload.source_ip), str(payload.destination_ip)
        if isinstance(payload.payload, L4Payload):
            src += f".{payload.payload.source_port}"
            dst += f".{payload.payload.destination_port}"
        name = {1: "ICMP", 6: "TCP", 17: "UDP"}.get(payload.protocol, f"proto {payload.protocol}")
        return f"{prefix}IP {src} > {dst}: {name}"
    return f"{prefix}{frame.source_mac} > {frame.destination_mac}, ethertype 0x{frame.ethertype:04x}"


def tcpdump(state: ShellState, command: Command, stdin: str) -> CommandResult:
    if len(command.args) < 2 or command.args[0] != "-i":
        return CommandResult(stderr="tcpdump: expected -i interface [filter]\n", exit_code=1)
    interface = command.args[1]
    capture = state.captures.get(interface)
    if capture is None:
        return CommandResult(stderr=f"tcpdump: unknown interface: {interface}\n", exit_code=1)
    words = deque(" ".join(command.args[2:]).lower().split())
    predicates = []
    try:
        while words:
            predicates.append(_predicate(words))
            if words and words[0] == "and":
                words.popleft()
                if not words:
                    raise ValueError("missing filter after and")
    except (ValueError, IndexError) as error:
        reason = "incomplete filter" if isinstance(error, IndexError) else str(error)
        return CommandResult(stderr=f"tcpdump: {reason}\n", exit_code=1)
    lines = (_summary(entry.frame) for entry in capture.snapshot() if all(test(entry.frame) for test in predicates))
    return CommandResult("".join(line + "\n" for line in lines))
