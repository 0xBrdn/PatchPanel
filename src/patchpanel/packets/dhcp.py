from dataclasses import dataclass
from ipaddress import IPv4Address
from typing import ClassVar

from patchpanel.addresses import normalize_mac


@dataclass(frozen=True)
class DhcpMessage:
    transaction_id: int
    client_mac: str

    def __post_init__(self) -> None:
        if not 0 <= self.transaction_id <= 0xFFFFFFFF:
            raise ValueError("DHCP transaction ID must fit in 32 bits")
        object.__setattr__(self, "client_mac", normalize_mac(self.client_mac))


@dataclass(frozen=True)
class DhcpDiscover(DhcpMessage):
    message_type: ClassVar[int] = 1


@dataclass(frozen=True)
class _LeaseMessage(DhcpMessage):
    server_id: IPv4Address
    client_ip: IPv4Address
    lease_seconds: int
    gateway: IPv4Address | None = None
    dns_servers: tuple[IPv4Address, ...] = ()

    def __post_init__(self) -> None:
        super().__post_init__()
        if not 0 <= self.lease_seconds <= 0xFFFFFFFF:
            raise ValueError("DHCP lease time must fit in 32 bits")


@dataclass(frozen=True)
class DhcpOffer(_LeaseMessage):
    message_type: ClassVar[int] = 2


@dataclass(frozen=True)
class DhcpRequest(DhcpMessage):
    message_type: ClassVar[int] = 3
    server_id: IPv4Address
    requested_ip: IPv4Address


@dataclass(frozen=True)
class DhcpAck(_LeaseMessage):
    message_type: ClassVar[int] = 5
