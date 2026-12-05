from dataclasses import dataclass
from ipaddress import IPv4Address

from patchpanel.addresses import normalize_mac
from patchpanel.packets.arp import ArpReply, ArpRequest
from patchpanel.packets.decode import message_kind, message_summary, packet_message
from patchpanel.packets.dhcp import DhcpMessage
from patchpanel.packets.dns import DnsQuery, DnsResponse
from patchpanel.packets.eapol import EAPOL_ETHERTYPE
from patchpanel.packets.frame import EthernetFrame, L3Payload, L4Payload
from patchpanel.packets.radius import RadiusPacket


def protocol_layers(frame: EthernetFrame) -> list[str]:
    names = ["ethernet"]
    if frame.ethertype == 0x0806:
        names.append("arp")
    elif frame.ethertype == EAPOL_ETHERTYPE:
        names.append("eapol")
    elif frame.ethertype == 0x0800:
        names.append("ipv4")
        packet = frame.payload
        if isinstance(packet, L3Payload):
            transport = {1: "icmp", 6: "tcp", 17: "udp"}.get(packet.protocol)
            if transport:
                names.append(transport)
            if isinstance(packet.payload, L4Payload):
                if isinstance(packet.payload.data, (DnsQuery, DnsResponse)):
                    names.append("dns")
                elif isinstance(packet.payload.data, DhcpMessage):
                    names.append("dhcp")
                elif isinstance(packet.payload.data, RadiusPacket):
                    names.append("radius")
    protocol, _ = message_kind(packet_message(frame))
    if protocol:
        names.append(protocol)
    return names


@dataclass(frozen=True, kw_only=True)
class PacketFilter:
    protocol: str | None = None
    source_ip: IPv4Address | None = None
    destination_ip: IPv4Address | None = None
    source_mac: str | None = None
    destination_mac: str | None = None
    vlan_id: int | None = None
    port: int | None = None
    source_port: int | None = None
    destination_port: int | None = None
    contains: str | None = None

    def __post_init__(self) -> None:
        for port in (self.port, self.source_port, self.destination_port):
            if port is not None and not 0 <= port <= 65535:
                raise ValueError("invalid transport port")
        if self.protocol is not None:
            object.__setattr__(self, "protocol", self.protocol.lower())
        if self.source_mac is not None:
            object.__setattr__(self, "source_mac", normalize_mac(self.source_mac))
        if self.destination_mac is not None:
            object.__setattr__(self, "destination_mac", normalize_mac(self.destination_mac))

    def matches(self, frame: EthernetFrame) -> bool:
        source_ip = destination_ip = None
        if isinstance(frame.payload, L3Payload):
            source_ip, destination_ip = frame.payload.source_ip, frame.payload.destination_ip
        elif isinstance(frame.payload, (ArpRequest, ArpReply)):
            source_ip, destination_ip = frame.payload.sender_ip, frame.payload.target_ip
        if any(port is not None for port in (self.port, self.source_port, self.destination_port)):
            ip = frame.payload
            if frame.ethertype != 0x0800 or not isinstance(ip, L3Payload) or ip.protocol not in (6, 17):
                return False
            transport = ip.payload
            if not isinstance(transport, L4Payload):
                return False
            if self.port is not None and self.port not in (transport.source_port, transport.destination_port):
                return False
            if self.source_port not in (None, transport.source_port) or self.destination_port not in (None, transport.destination_port):
                return False
        if self.contains is not None:
            message = packet_message(frame)
            visible = (message.decode("utf-8", errors="replace") if isinstance(message, bytes)
                       else message_summary(message) or str(message))
            if self.contains not in visible:
                return False
        return (
            (self.protocol is None or self.protocol in protocol_layers(frame))
            and (self.source_ip is None or self.source_ip == source_ip)
            and (self.destination_ip is None or self.destination_ip == destination_ip)
            and (self.source_mac is None or self.source_mac == frame.source_mac)
            and (self.destination_mac is None or self.destination_mac == frame.destination_mac)
            and (self.vlan_id is None or self.vlan_id == frame.vlan_id)
        )
