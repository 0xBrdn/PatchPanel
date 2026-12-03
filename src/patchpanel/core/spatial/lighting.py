from dataclasses import dataclass
from math import dist, isfinite

from patchpanel.core.spatial.grid import Position


@dataclass(frozen=True)
class LightSource:
    position: Position
    radius_tiles: float
    intensity: float = 1.0

    def __post_init__(self) -> None:
        if not isfinite(self.radius_tiles) or self.radius_tiles <= 0:
            raise ValueError("Light radius must be finite and positive")
        if not 0 <= self.intensity <= 1:
            raise ValueError("Light intensity must be between 0 and 1")

    def level_at(self, tile: Position) -> float:
        return self.intensity * max(0.0, 1 - dist(self.position, tile) / self.radius_tiles)


@dataclass(frozen=True)
class RoomLighting:
    ambient: float = 1.0
    sources: tuple[LightSource, ...] = ()

    def __post_init__(self) -> None:
        if not 0 <= self.ambient <= 1:
            raise ValueError("Ambient light level must be between 0 and 1")

    def level_at(self, tile: Position) -> float:
        """Add local light to ambient light, saturating at full visibility."""
        return min(1.0, self.ambient + sum(source.level_at(tile) for source in self.sources))
