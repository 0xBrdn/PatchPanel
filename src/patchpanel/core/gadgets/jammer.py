from dataclasses import dataclass
from math import hypot, isfinite

from patchpanel.core.clock import SimClock
from patchpanel.core.floors import FloorPosition
from patchpanel.core.gadgets import Gadget
from patchpanel.packets.frame import EthernetFrame


@dataclass(frozen=True, kw_only=True)
class Jammer(Gadget):
    radius_tiles: float
    duration_ticks: int

    def __post_init__(self) -> None:
        super().__post_init__()
        if not isfinite(self.radius_tiles) or self.radius_tiles < 0:
            raise ValueError("Jammer radius must be finite and nonnegative")
        if type(self.duration_ticks) is not int or self.duration_ticks < 1:
            raise ValueError("Jammer duration must be a positive number of ticks")


class RadioInterference:
    def __init__(self, clock: SimClock) -> None:
        self._clock = clock
        self._zones: list[tuple[FloorPosition, float, int]] = []

    def activate(self, origin: FloorPosition, jammer: Jammer) -> None:
        zone = (origin, jammer.radius_tiles, self._clock.tick + jammer.duration_ticks)
        self._zones.append(zone)
        self._clock.schedule(jammer.duration_ticks, lambda: self._zones.remove(zone))

    def affects(self, position: FloorPosition) -> bool:
        return any(
            self._clock.tick < end and origin.building_id == position.building_id
            and origin.floor_number == position.floor_number
            and hypot(origin.x - position.x, origin.y - position.y) <= radius
            for origin, radius, end in self._zones
        )


@dataclass
class AccessPoint:
    id: str
    position: FloorPosition
    interference: RadioInterference
    online: bool = True

    def forward(self, frame: EthernetFrame) -> EthernetFrame | None:
        return frame if self.online and not self.interference.affects(self.position) else None
