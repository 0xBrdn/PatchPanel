from collections import deque
from collections.abc import Callable
from ipaddress import IPv4Address
from shlex import split

from patchpanel.packets.arp import ArpReply, ArpRequest
from patchpanel.packets.capture import CapturedFrame
from patchpanel.packets.decode import PROTOCOL_NAMES, message_summary, packet_message
from patchpanel.packets.filter import PacketFilter
from patchpanel.packets.frame import EthernetFrame, L3Payload, L4Payload


_PROTOCOLS = {"ip": "ipv4", "ethernet": "ethernet", "arp": "arp", "icmp": "icmp", "udp": "udp",
              "tcp": "tcp", "dns": "dns", "dhcp": "dhcp", "radius": "radius", "eapol": "eapol"}


def _predicate(words: deque[str]) -> Callable[[EthernetFrame], bool]:
    token = words.popleft().lower()
    if token in _PROTOCOLS:
        return PacketFilter(protocol=_PROTOCOLS[token]).matches
    if token in PROTOCOL_NAMES or token == "ipv4":
        return PacketFilter(protocol=token).matches
    if token == "contains":
        return PacketFilter(contains=words.popleft()).matches
    if token == "vlan":
        vlan = int(words.popleft())
        if not 0 <= vlan <= 4094:
            raise ValueError("invalid VLAN ID")
        return PacketFilter(vlan_id=vlan).matches

    direction = token if token in ("src", "dst") else None
    if direction:
        token = words.popleft().lower()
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
        if direction == "src":
            return PacketFilter(source_port=port).matches
        if direction == "dst":
            return PacketFilter(destination_port=port).matches
        return PacketFilter(port=port).matches
    raise ValueError(f"unsupported filter: {token}")


def frame_summary(frame: EthernetFrame | CapturedFrame) -> str:
    if isinstance(frame, CapturedFrame):
        stage = f"NAT {frame.nat_view} " if frame.nat_view else ""
        return stage + frame_summary(frame.frame)
    decoded = message_summary(packet_message(frame))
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
        return f"{prefix}IP {src} > {dst}: {decoded or name}"
    if decoded:
        return prefix + decoded
    return f"{prefix}{frame.source_mac} > {frame.destination_mac}, ethertype 0x{frame.ethertype:04x}"


def compile_filter(expression: str) -> Callable[[EthernetFrame | CapturedFrame], bool]:
    words = deque(split(expression))
    stage_filter = None
    predicates = []
    while words:
        if words[0].lower() == "nat":
            words.popleft()
            stage = words.popleft().lower()
            if stage not in ("pre", "post"):
                raise ValueError("expected nat pre or nat post")
            if stage_filter and stage_filter != stage:
                raise ValueError("conflicting NAT views")
            stage_filter = stage
        else:
            predicates.append(_predicate(words))
        if words and words[0].lower() == "and":
            words.popleft()
            if not words:
                raise ValueError("missing filter after and")

    def matches(packet: EthernetFrame | CapturedFrame) -> bool:
        if stage_filter and (not isinstance(packet, CapturedFrame) or stage_filter != packet.nat_view):
            return False
        frame = packet.frame if isinstance(packet, CapturedFrame) else packet
        return all(test(frame) for test in predicates)

    return matches
