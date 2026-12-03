from collections.abc import Set
from dataclasses import dataclass
from math import atan2, degrees, hypot, isfinite, remainder

from patchpanel.core.spatial.grid import Position, TileGrid
from patchpanel.core.spatial.lighting import RoomLighting
from patchpanel.core.spatial.sight import has_line_of_sight


@dataclass(frozen=True)
class VisionCone:
    """Tile-centered view with a clockwise heading from east (+x) toward south (+y)."""

    origin: Position
    facing_degrees: float
    fov_degrees: float
    range_tiles: float

    def __post_init__(self) -> None:
        if not isfinite(self.facing_degrees):
            raise ValueError("Facing angle must be finite")
        if not 0 <= self.fov_degrees <= 360:
            raise ValueError("Field of view must be between 0 and 360 degrees")
        if not isfinite(self.range_tiles) or self.range_tiles < 0:
            raise ValueError("Vision range must be finite and nonnegative")

    def can_see(
        self,
        grid: TileGrid,
        target: Position,
        *,
        lighting: RoomLighting = RoomLighting(),
        closed_doors: Set[Position] = frozenset(),
        opaque_furniture: Set[Position] = frozenset(),
    ) -> bool:
        dx = target[0] - self.origin[0]
        dy = target[1] - self.origin[1]
        if hypot(dx, dy) > self.range_tiles * lighting.level_at(target):
            return False
        if dx or dy:
            bearing = degrees(atan2(dy, dx))
            offset = remainder(bearing - self.facing_degrees % 360, 360)
            if abs(offset) > self.fov_degrees / 2:
                return False
        return has_line_of_sight(grid, self.origin, target, closed_doors=closed_doors,
                                 opaque_furniture=opaque_furniture)
