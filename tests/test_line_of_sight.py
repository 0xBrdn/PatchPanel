import pytest

from patchpanel.core.spatial.grid import Position, Surface, Tile, TileGrid
from patchpanel.core.spatial.sight import has_line_of_sight

OPEN = Tile(Surface.TILE)
GRID = TileGrid(((OPEN,) * 5,) * 5)


@pytest.mark.parametrize(("target", "blocker"), [
    ((4, 0), (2, 0)), ((0, 4), (0, 2)), ((4, 1), (2, 1)), ((1, 4), (1, 2)),
    ((2, 2), (1, 0)), ((2, 2), (0, 1)),
])
def test_ray_checks_all_touched_tiles_in_both_directions(target: Position, blocker: Position) -> None:
    for start, end in (((0, 0), target), (target, (0, 0))):
        assert has_line_of_sight(GRID, start, end, opaque_furniture={(4, 4)})
        assert not has_line_of_sight(GRID, start, end, opaque_furniture={blocker})


def test_doors_furniture_and_wall_layers() -> None:
    glass = Tile(Surface.TILE, blocks_movement=True)
    wall = Tile(Surface.CONCRETE, blocks_sight=True)
    grid = TileGrid(((OPEN, glass, OPEN, wall, OPEN),))
    start, end = (0, 0), (2, 0)
    doors = {(1, 0)}
    assert not has_line_of_sight(grid, start, end, closed_doors=doors)
    doors.clear()
    assert has_line_of_sight(grid, start, end, closed_doors=doors)
    assert not has_line_of_sight(grid, start, end, opaque_furniture={(1, 0)})
    assert not has_line_of_sight(grid, start, (4, 0))


def test_endpoint_visibility_and_bounds() -> None:
    assert has_line_of_sight(GRID, (2, 2), (2, 2))
    assert not has_line_of_sight(GRID, (2, 2), (2, 2), closed_doors={(2, 2)})
    assert not has_line_of_sight(GRID, (0, 0), (5, 0))
    assert not has_line_of_sight(GRID, (-1, 0), (0, 0))
