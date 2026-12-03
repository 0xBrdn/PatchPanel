from dataclasses import dataclass
from ipaddress import IPv4Address, IPv4Network
from typing import ClassVar

BGP_PORT = 179


@dataclass(frozen=True)
class BgpOpen:
    autonomous_system: int
    router_id: IPv4Address
    hold_time: int
    version: ClassVar[int] = 4

    def __post_init__(self) -> None:
        if not 0 <= self.autonomous_system <= 0xFFFFFFFF:
            raise ValueError("AS number must fit in 32 bits")
        if self.hold_time != 0 and not 3 <= self.hold_time <= 65535:
            raise ValueError("BGP hold time must be zero or between 3 and 65535 seconds")


@dataclass(frozen=True)
class BgpKeepalive:
    pass


@dataclass(frozen=True)
class BgpUpdate:
    announced: tuple[IPv4Network, ...] = ()
    withdrawn: tuple[IPv4Network, ...] = ()
    as_path: tuple[int, ...] = ()
    next_hop: IPv4Address | None = None


@dataclass(frozen=True)
class BgpNotification:
    error_code: int
    error_subcode: int
    data: bytes = b""

    def __post_init__(self) -> None:
        if not (0 <= self.error_code <= 255 and 0 <= self.error_subcode <= 255):
            raise ValueError("BGP notification codes must fit in one byte")


type BgpMessage = BgpOpen | BgpKeepalive | BgpUpdate | BgpNotification
