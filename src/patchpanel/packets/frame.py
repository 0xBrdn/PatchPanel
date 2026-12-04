from dataclasses import dataclass
from enum import IntFlag
from ipaddress import IPv4Address
from typing import ClassVar

from patchpanel.addresses import normalize_mac
from patchpanel.packets.arp import ArpReply, ArpRequest
from patchpanel.packets.bgp import BgpMessage
from patchpanel.packets.dhcp import DhcpMessage
from patchpanel.packets.dns import DnsQuery, DnsResponse
from patchpanel.packets.eapol import EapolPayload
from patchpanel.packets.http_tls import WebMessage
from patchpanel.packets.icmp import IcmpEchoReply, IcmpEchoRequest, IcmpTimeExceeded, IcmpUnreachable
from patchpanel.packets.ipsec import EspSummary, IsakmpSummary
from patchpanel.packets.kerberos import KerberosMessage
from patchpanel.packets.lacp import LacpPdu
from patchpanel.packets.name_resolution import NameQuery, NameResponse
from patchpanel.packets.ntlm import NtlmMessage
from patchpanel.packets.radius import RadiusPacket
from patchpanel.packets.remote_access import RemoteAccessMessage
from patchpanel.packets.snmp import SnmpMessage
from patchpanel.packets.syslog import SyslogMessage


@dataclass(frozen=True)
class L2Payload:
    data: bytes = b""


type TransportData = (
    bytes | DhcpMessage | DnsQuery | DnsResponse | NameQuery | NameResponse | RadiusPacket | SnmpMessage | SyslogMessage
    | KerberosMessage
)


@dataclass(frozen=True)
class L4Payload:
    source_port: int
    destination_port: int
    data: TransportData = b""

    def __post_init__(self) -> None:
        if not (0 <= self.source_port <= 65535 and 0 <= self.destination_port <= 65535):
            raise ValueError("Transport ports must be between 0 and 65535")


class TcpFlag(IntFlag):
    FIN = 0x01
    SYN = 0x02
    RST = 0x04
    PSH = 0x08
    ACK = 0x10
    URG = 0x20
    ECE = 0x40
    CWR = 0x80


@dataclass(frozen=True)
class TcpSegment(L4Payload):
    data: TransportData | RemoteAccessMessage | WebMessage | NtlmMessage | BgpMessage = b""
    protocol: ClassVar[int] = 6
    sequence: int = 0
    acknowledgment: int = 0
    flags: TcpFlag = TcpFlag(0)

    def __post_init__(self) -> None:
        super().__post_init__()
        if not (0 <= self.sequence <= 0xFFFFFFFF and 0 <= self.acknowledgment <= 0xFFFFFFFF):
            raise ValueError("TCP sequence and acknowledgment numbers must fit in 32 bits")


@dataclass(frozen=True)
class UdpDatagram(L4Payload):
    data: TransportData | IsakmpSummary = b""
    protocol: ClassVar[int] = 17


@dataclass(frozen=True)
class L3Payload:
    source_ip: IPv4Address
    destination_ip: IPv4Address
    protocol: int
    payload: L4Payload | IcmpEchoRequest | IcmpEchoReply | IcmpTimeExceeded | IcmpUnreachable | EspSummary | bytes
    ttl: int = 64

    def __post_init__(self) -> None:
        if type(self.ttl) is not int or not 0 <= self.ttl <= 255:
            raise ValueError("IPv4 TTL must be an integer between 0 and 255")
        if not 0 <= self.protocol <= 255:
            raise ValueError("IP protocol must be between 0 and 255")
        if isinstance(self.payload, (TcpSegment, UdpDatagram, EspSummary)) and self.payload.protocol != self.protocol:
            raise ValueError("IP protocol does not match the transport payload")


@dataclass(frozen=True)
class EthernetFrame:
    source_mac: str
    destination_mac: str
    ethertype: int
    payload: L2Payload | L3Payload | ArpRequest | ArpReply | EapolPayload | LacpPdu
    vlan_id: int | None = None

    def __post_init__(self) -> None:
        if not 0x0600 <= self.ethertype <= 0xFFFF:
            raise ValueError("EtherType must be between 0x0600 and 0xFFFF")
        if self.vlan_id is not None and not 0 <= self.vlan_id <= 4094:
            raise ValueError("VLAN ID must be between 0 and 4094")
        object.__setattr__(self, "source_mac", normalize_mac(self.source_mac))
        object.__setattr__(self, "destination_mac", normalize_mac(self.destination_mac))
