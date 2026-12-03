from patchpanel.core.spatial.grid import Surface, Tile, TileGrid
from patchpanel.core.spatial.pathfinding import find_path
from patchpanel.core.world import Door

FLOOR = Tile(Surface.TILE)
WALL = Tile(Surface.CONCRETE, blocks_movement=True)


def test_locked_door_changes_the_shortest_route() -> None:
    grid = TileGrid(((FLOOR, FLOOR, FLOOR), (FLOOR, FLOOR, FLOOR)))
    door = Door("lab", "hall", "lab", locked=True, required_badge_level=2)
    doors = {(1, 0): door}
    direct = ((0, 0), (1, 0), (2, 0))
    detour = ((0, 0), (0, 1), (1, 1), (2, 1), (2, 0))

    for level in (None, 1):
        assert find_path(grid, (0, 0), (2, 0), doors=doors, badge_level=level) == detour
    assert find_path(grid, (0, 0), (2, 0), doors=doors, badge_level=2) == direct
    assert door.locked
    door.locked = False
    assert find_path(grid, (0, 0), (2, 0), doors=doors) == direct


def test_cardinal_paths_respect_walls_bounds_and_blocked_endpoints() -> None:
    grid = TileGrid(((FLOOR, WALL), (WALL, FLOOR)))
    assert find_path(grid, (0, 0), (0, 0)) == ((0, 0),)
    assert find_path(grid, (0, 0), (1, 1)) == ()
    for blocked in ((-1, 0), (0, 2), (1, 0)):
        assert find_path(grid, blocked, (0, 0)) == ()
        assert find_path(grid, (0, 0), blocked) == ()


def test_door_access_is_checked_at_endpoints() -> None:
    grid = TileGrid(((FLOOR, FLOOR),))
    doors = {(1, 0): Door("lab", "hall", "lab", locked=True)}
    assert find_path(grid, (0, 0), (1, 0), doors=doors) == ()
    assert find_path(grid, (1, 0), (0, 0), doors=doors) == ()
    assert find_path(grid, (1, 0), (1, 0), doors=doors) == ()
