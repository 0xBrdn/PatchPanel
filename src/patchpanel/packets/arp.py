from dataclasses import dataclass
from ipaddress import IPv4Address
from typing import ClassVar

from patchpanel.addresses import normalize_mac


@dataclass(frozen=True)
class _ArpPacket:
    sender_ip: IPv4Address
    sender_mac: str
    target_ip: IPv4Address
    target_mac: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "sender_mac", normalize_mac(self.sender_mac))
        object.__setattr__(self, "target_mac", normalize_mac(self.target_mac))


@dataclass(frozen=True)
class ArpRequest(_ArpPacket):
    opcode: ClassVar[int] = 1
    target_mac: str = "00:00:00:00:00:00"


@dataclass(frozen=True)
class ArpReply(_ArpPacket):
    opcode: ClassVar[int] = 2
