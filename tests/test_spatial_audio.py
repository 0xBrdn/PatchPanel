from math import hypot

import pytest

from patchpanel.audio.spatial import StereoGain, stereo_gain
from patchpanel.core.spatial.grid import Surface, Tile, TileGrid
from patchpanel.core.spatial.noise import received_level


def test_stereo_direction_and_distance() -> None:
    grid = TileGrid(((Tile(Surface.TILE),) * 5,) * 5)
    listener = (2, 2)
    center = stereo_gain(grid, listener, listener)
    assert center.left == center.right
    assert hypot(center.left, center.right) == pytest.approx(1)
    assert stereo_gain(grid, (3, 2), listener) == StereoGain(0, 0.5)
    assert stereo_gain(grid, (0, 2), listener) == StereoGain(1 / 3, 0)
    vertical = stereo_gain(grid, (2, 0), listener)
    assert vertical.left == vertical.right < center.left
    assert stereo_gain(grid, (-1, 2), listener) == StereoGain(0, 0)


def test_audio_and_hearing_share_wall_and_door_transmission() -> None:
    floor = Tile(Surface.CARPET)
    rows = [[floor] * 5 for _ in range(3)]
    rows[1][2] = Tile(Surface.CONCRETE, blocks_movement=True)
    grid = TileGrid(tuple(tuple(row) for row in rows))
    source, listener = (0, 0), (4, 2)
    open_gain = stereo_gain(grid, source, listener)
    closed = {(3, 1)}
    gain = stereo_gain(grid, source, listener, closed_doors=closed)
    assert 0 < gain.right < gain.left
    assert gain.left == pytest.approx(open_gain.left * 0.5)
    assert hypot(gain.left, gain.right) == pytest.approx(received_level(grid, source, listener, 1, closed_doors=closed))
