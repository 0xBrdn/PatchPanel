from collections.abc import Set
from enum import StrEnum
from math import dist, isfinite

from patchpanel.core.spatial.grid import Position, Surface, TileGrid, ray_tiles


class MovementMode(StrEnum):
    SNEAK = "sneak"
    WALK = "walk"
    RUN = "run"


_SURFACE_LEVEL = {
    Surface.CARPET: 0.3,
    Surface.TILE: 0.7,
    Surface.METAL_GRATING: 1.0,
    Surface.CONCRETE: 0.6,
    Surface.RAISED_FLOOR: 0.8,
}
_MODE_GAIN = {MovementMode.SNEAK: 0.4, MovementMode.WALK: 1.0, MovementMode.RUN: 1.6}


def footstep_level(surface: Surface, mode: MovementMode) -> float:
    return _SURFACE_LEVEL[surface] * _MODE_GAIN[mode]


def received_level(
    grid: TileGrid, source: Position, listener: Position, level: float, *,
    closed_doors: Set[Position] = frozenset(),
) -> float:
    """Apply distance falloff and a transmission factor for each intervening barrier."""
    if not isfinite(level) or level < 0:
        raise ValueError("Noise level must be finite and nonnegative")
    if not grid.contains(*source) or not grid.contains(*listener):
        return 0.0
    gain = 1 / (1 + dist(source, listener))
    for tile in ray_tiles(source, listener):
        if tile == source or tile == listener:
            continue
        if tile in closed_doors:
            gain *= 0.5
        elif grid.tile_at(*tile).blocks_movement:
            gain *= 0.25
    return level * gain


def can_hear(
    grid: TileGrid, source: Position, listener: Position, level: float, threshold: float, *,
    closed_doors: Set[Position] = frozenset(),
) -> bool:
    if not isfinite(threshold) or threshold <= 0:
        raise ValueError("Hearing threshold must be finite and positive")
    return received_level(grid, source, listener, level, closed_doors=closed_doors) >= threshold
