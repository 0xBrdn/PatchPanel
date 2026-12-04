from collections.abc import Set
from dataclasses import dataclass
from math import hypot, sqrt

from patchpanel.core.spatial.grid import Position, TileGrid
from patchpanel.core.spatial.noise import received_level


@dataclass(frozen=True)
class StereoGain:
    left: float
    right: float


def stereo_gain(
    grid: TileGrid, source: Position, listener: Position, *, closed_doors: Set[Position] = frozenset(),
) -> StereoGain:
    """Apply the noise model's transmission and pan with equal power along the map's x-axis."""
    gain = received_level(grid, source, listener, 1.0, closed_doors=closed_doors)
    return pan_gain(source, listener, gain)


def pan_gain(source: Position, listener: Position, gain: float) -> StereoGain:
    if gain == 0:
        return StereoGain(0.0, 0.0)
    dx = source[0] - listener[0]
    dy = source[1] - listener[1]
    distance = hypot(dx, dy)
    pan = dx / distance if distance else 0.0
    return StereoGain(gain * sqrt((1 - pan) / 2), gain * sqrt((1 + pan) / 2))
