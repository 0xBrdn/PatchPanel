from dataclasses import dataclass
from enum import IntEnum

from patchpanel.packets.dns import DnsRecord


class NameService(IntEnum):
    LLMNR = 5355
    NBT_NS = 137
    MDNS = 5353


@dataclass(frozen=True)
class _NameMessage:
    service: NameService
    transaction_id: int
    name: str
    record_type: str

    def __post_init__(self) -> None:
        if not 0 <= self.transaction_id <= 65535:
            raise ValueError("Name service transaction ID must fit in 16 bits")


@dataclass(frozen=True)
class NameQuery(_NameMessage):
    pass


@dataclass(frozen=True)
class NameResponse(_NameMessage):
    answers: tuple[DnsRecord, ...] = ()
    response_code: int = 0

    def __post_init__(self) -> None:
        super().__post_init__()
        if not 0 <= self.response_code <= 15:
            raise ValueError("Name service response code must fit in 4 bits")
