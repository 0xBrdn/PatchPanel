from dataclasses import dataclass
from enum import StrEnum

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

    def __post_init__(self) -> None:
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
