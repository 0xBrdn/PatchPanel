from collections import deque
from dataclasses import dataclass

from patchpanel.core.events import PortRef
from patchpanel.packets.filter import PacketFilter
from patchpanel.packets.frame import EthernetFrame


@dataclass(frozen=True)
class CapturedFrame:
    interface: PortRef
    frame: EthernetFrame


class CaptureBuffer:
    def __init__(self, capacity: int) -> None:
        if capacity < 1:
            raise ValueError("Capture capacity must be positive")
        self._frames: deque[CapturedFrame] = deque(maxlen=capacity)
        self._interface: PortRef | None = None

    def attach(self, interface: PortRef) -> None:
        self._interface = interface

    def detach(self) -> None:
        self._interface = None

    def record(self, interface: PortRef, frame: EthernetFrame) -> None:
        if interface == self._interface:
            self._frames.append(CapturedFrame(interface, frame))

    def snapshot(self, packet_filter: PacketFilter | None = None) -> tuple[CapturedFrame, ...]:
        if packet_filter is None:
            return tuple(self._frames)
        return tuple(entry for entry in self._frames if packet_filter.matches(entry.frame))
