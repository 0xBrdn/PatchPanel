from collections.abc import Iterable
from dataclasses import dataclass, field
from enum import StrEnum

from patchpanel.core.events import PortRef
from patchpanel.core.world import NetworkInterface
from patchpanel.packets.capture import CaptureBuffer
from patchpanel.packets.frame import EthernetFrame


class SpanDirection(StrEnum):
    RX = "rx"
    TX = "tx"
    BOTH = "both"


@dataclass
class SpanSession:
    sources: dict[str, SpanDirection] = field(default_factory=dict)
    destination: str | None = None
    capture: CaptureBuffer = field(default_factory=lambda: CaptureBuffer(256))


class LocalSpan:
    def __init__(self, device_id: str, ports: Iterable[NetworkInterface]) -> None:
        self.sessions: dict[int, SpanSession] = {}
        self._device_id = device_id
        self._ports = {port.id: port for port in ports}

    def _session(self, number: int, port: str) -> SpanSession:
        if number < 1:
            raise ValueError("SPAN session number must be positive")
        if port not in self._ports:
            raise ValueError(f"Unknown switch port: {port}")
        if number not in self.sessions:
            self.sessions[number] = SpanSession()
        return self.sessions[number]

    def is_destination(self, port: str) -> bool:
        return any(session.destination == port for session in self.sessions.values())

    def set_source(self, number: int, port: str, direction: SpanDirection = SpanDirection.BOTH) -> None:
        if self.is_destination(port):
            raise ValueError("A SPAN destination cannot be a source")
        direction = SpanDirection(direction)
        self._session(number, port).sources[port] = direction

    def set_destination(self, number: int, port: str) -> None:
        if any(port in session.sources or (other != number and session.destination == port)
               for other, session in self.sessions.items()):
            raise ValueError("SPAN destination port is already in use")
        session = self._session(number, port)
        if session.destination != port:
            session.destination = port
            session.capture = CaptureBuffer(256)
            session.capture.attach(PortRef(self._device_id, port))

    def observe(self, port: str, direction: SpanDirection, frame: EthernetFrame) -> None:
        for session in self.sessions.values():
            if session.destination is None or session.sources.get(port) not in (direction, SpanDirection.BOTH):
                continue
            destination = self._ports[session.destination]
            if destination.admin_up and destination.link_up:
                session.capture.record(PortRef(self._device_id, destination.id), frame)
