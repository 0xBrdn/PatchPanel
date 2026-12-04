from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    from patchpanel.packets.frame import L3Payload

ISAKMP_PORT = 500
ESP_PROTOCOL = 50


@dataclass(frozen=True)
class IsakmpSummary:
    initiator_cookie: int
    responder_cookie: int
    exchange_type: int
    message_id: int = 0
    encrypted: bool = False

    def __post_init__(self) -> None:
        if not all(0 <= cookie < 1 << 64 for cookie in (self.initiator_cookie, self.responder_cookie)):
            raise ValueError("ISAKMP cookies must fit in 64 bits")
        if not 0 <= self.exchange_type <= 255 or not 0 <= self.message_id <= 0xFFFFFFFF:
            raise ValueError("ISAKMP exchange type or message ID out of range")


@dataclass(frozen=True)
class EspSummary:
    spi: int
    sequence: int
    inner: L3Payload | None = field(default=None, repr=False, kw_only=True)
    protocol: ClassVar[int] = ESP_PROTOCOL

    def __post_init__(self) -> None:
        if not (0 <= self.spi <= 0xFFFFFFFF and 0 <= self.sequence <= 0xFFFFFFFF):
            raise ValueError("ESP SPI and sequence number must fit in 32 bits")
