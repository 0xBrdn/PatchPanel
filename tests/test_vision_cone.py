import pytest

from patchpanel.core.spatial.grid import Surface, Tile, TileGrid
from patchpanel.core.spatial.vision import VisionCone

GRID = TileGrid(((Tile(Surface.TILE),) * 11,) * 11)


def test_field_of_view_includes_edges_on_both_sides_of_east() -> None:
    cone = VisionCone((5, 5), facing_degrees=360, fov_degrees=90, range_tiles=5)
    assert cone.can_see(GRID, (8, 2))
    assert cone.can_see(GRID, (8, 8))
    assert not cone.can_see(GRID, (7, 8))
    assert not cone.can_see(GRID, (4, 5))


def test_range_uses_euclidean_tile_distance() -> None:
    cone = VisionCone((5, 5), -270, 180, 5)
    assert cone.can_see(GRID, (8, 9))
    assert not cone.can_see(GRID, (9, 9))
    assert not cone.can_see(GRID, (5, 4))


def test_visibility_requires_an_unobstructed_ray() -> None:
    cone = VisionCone((2, 2), 180, 360, 8)
    target = (5, 2)
    assert cone.can_see(GRID, target)
    assert not cone.can_see(GRID, target, closed_doors={(3, 2)})
    assert not cone.can_see(GRID, target, opaque_furniture={(4, 2)})
    assert not cone.can_see(GRID, (-1, 2))


def test_zero_range_and_zero_width() -> None:
    cone = VisionCone((2, 2), 90, 0, 0)
    assert cone.can_see(GRID, cone.origin)
    assert not cone.can_see(GRID, (2, 3))
    ray = VisionCone((2, 2), 90, 0, 3)
    assert ray.can_see(GRID, (2, 5))
    assert not ray.can_see(GRID, (3, 4))


@pytest.mark.parametrize(("heading", "fov", "reach"), [
    (float("nan"), 90, 1), (0, -1, 1), (0, 361, 1), (0, 90, -1), (0, 90, float("inf")),
])
def test_invalid_cone(heading: float, fov: float, reach: float) -> None:
    with pytest.raises(ValueError):
        VisionCone((0, 0), heading, fov, reach)
