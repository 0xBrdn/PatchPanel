from dataclasses import dataclass
from ipaddress import IPv4Address
from typing import ClassVar


@dataclass(frozen=True)
class _IcmpEcho:
    code: ClassVar[int] = 0
    identifier: int
    sequence: int
    data: bytes = b""

    def __post_init__(self) -> None:
        if not (0 <= self.identifier <= 65535 and 0 <= self.sequence <= 65535):
            raise ValueError("Echo identifier and sequence must be between 0 and 65535")


@dataclass(frozen=True)
class IcmpEchoRequest(_IcmpEcho):
    type: ClassVar[int] = 8


@dataclass(frozen=True)
class IcmpEchoReply(_IcmpEcho):
    type: ClassVar[int] = 0


@dataclass(frozen=True)
class IcmpTimeExceeded:
    type: ClassVar[int] = 11
    code: ClassVar[int] = 0
    destination: IPv4Address
    echo: IcmpEchoRequest


@dataclass(frozen=True)
class IcmpUnreachable:
    destination: IPv4Address
    type: ClassVar[int] = 3
    code: ClassVar[int] = 3
