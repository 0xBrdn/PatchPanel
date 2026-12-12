from collections import deque
from dataclasses import dataclass
from typing import Literal

from patchpanel.core.events import PortRef
from patchpanel.packets.filter import PacketFilter
from patchpanel.packets.frame import EthernetFrame


type NatView = Literal["pre", "post"]


@dataclass(frozen=True)
class CapturedFrame:
    interface: PortRef
    frame: EthernetFrame
    nat_view: NatView | None = None


class CaptureBuffer:
    def __init__(self, capacity: int) -> None:
        if capacity < 1:
            raise ValueError("Capture capacity must be positive")
        self._frames: deque[CapturedFrame] = deque(maxlen=capacity)
        self._interface: PortRef | None = None
        self.total_recorded = 0

    def attach(self, interface: PortRef) -> None:
        self._interface = interface

    def detach(self) -> None:
        self._interface = None

    def record(self, interface: PortRef, frame: EthernetFrame, *, nat_view: NatView | None = None) -> None:
        if interface == self._interface:
            self.total_recorded += 1
            self._frames.append(CapturedFrame(interface, frame, nat_view))

    def snapshot(self, packet_filter: PacketFilter | None = None, *, nat_view: NatView | None = None) -> tuple[CapturedFrame, ...]:
        return tuple(
            entry for entry in self._frames
            if (nat_view is None or entry.nat_view == nat_view)
            and (packet_filter is None or packet_filter.matches(entry.frame))
        )
