from collections.abc import Set
from dataclasses import dataclass, field
from enum import StrEnum

from patchpanel.core.events import CameraDetected
from patchpanel.core.security.camera_network import CameraNetwork
from patchpanel.core.spatial.grid import Position
from patchpanel.core.topology import World
from patchpanel.core.floors import FloorPosition
from patchpanel.core.spatial.vision import VisionCone


class CameraState(StrEnum):
    ONLINE = "online"
    OFFLINE = "offline"
    LOOPED = "looped"
    TAMPERED = "tampered"


@dataclass
class Camera:
    id: str
    position: FloorPosition
    facing_degrees: float
    fov_degrees: float
    range_tiles: float
    sweep_arc_degrees: float = 0.0
    sweep_period_ticks: int = 120
    state: CameraState = CameraState.ONLINE
    network: CameraNetwork | None = field(default=None, kw_only=True)
    _visible: set[str] = field(default_factory=set, init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self.network is not None and self.network.device.id != self.id:
            raise ValueError("Camera and network device IDs must match")
        if not 0 <= self.sweep_arc_degrees <= 360:
            raise ValueError("Sweep arc must be between 0 and 360 degrees")
        if type(self.sweep_period_ticks) is not int or self.sweep_period_ticks < 1:
            raise ValueError("Sweep period must be a positive number of ticks")
        self.state = CameraState(self.state)
        self.cone_at(0)

    def cone_at(self, tick: int) -> VisionCone:
        """Return the physical view at a simulation tick, starting at center and sweeping clockwise."""
        if type(tick) is not int or tick < 0:
            raise ValueError("Camera tick must be a nonnegative integer")
        phase = (tick % self.sweep_period_ticks) / self.sweep_period_ticks
        if phase < 0.25:
            displacement = phase
        elif phase < 0.75:
            displacement = 0.5 - phase
        else:
            displacement = phase - 1
        heading = (self.facing_degrees + displacement * 2 * self.sweep_arc_degrees) % 360
        return VisionCone((self.position.x, self.position.y), heading, self.fov_degrees, self.range_tiles)

    def scan(
        self, world: World, *, closed_doors: Set[Position] = frozenset(),
        opaque_furniture: Set[Position] = frozenset(),
    ) -> tuple[str, ...]:
        """Return visible actor IDs and publish sightings when actors enter the live view."""
        if self.state != CameraState.ONLINE:
            self._visible.clear()
            return ()
        floor = next((floor for building in world.campus.buildings if building.id == self.position.building_id
                      for floor in building.floors if floor.number == self.position.floor_number), None)
        if floor is None or floor.grid is None:
            self._visible.clear()
            return ()
        tick = world.clock.tick
        cone = self.cone_at(tick)
        lighting = {room.id: room.lighting for room in world.rooms}
        visible = []
        sightings = []
        for actor in world.actors:
            if actor.in_transit or actor.room_id not in floor.room_ids:
                continue
            if cone.can_see(floor.grid, actor.position, lighting=lighting[actor.room_id],
                            closed_doors=closed_doors, opaque_furniture=opaque_furniture):
                visible.append(actor.id)
                if actor.id not in self._visible:
                    sightings.append(CameraDetected(self.id, actor.id, actor.room_id, actor.position, tick))
        self._visible = set(visible)
        for sighting in sightings:
            world.cabling.events.publish(sighting)
        return tuple(visible)
