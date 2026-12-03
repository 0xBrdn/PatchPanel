import pytest

from patchpanel.core.spatial.grid import Surface, Tile, TileGrid
from patchpanel.core.spatial.index import SpatialIndex
from patchpanel.core.spatial.lighting import RoomLighting
from patchpanel.core.spatial.vision import VisionCone


def test_radius_filters_by_distance_across_cell_boundaries() -> None:
    index = SpatialIndex(cell_size=2)
    for name, position in [
        ("guard", (2, 1)), ("desk", (-1, 0)), ("rack", (3, 0)), ("camera", (3, 1)),
    ]:
        index.update(name, position)
    assert index.nearby((1, 0), 2) == ("desk", "guard", "rack")
    assert index.nearby((1, 0), 1.5) == ("guard",)
    assert index.nearby((1, 0), 10**8) == ("camera", "desk", "guard", "rack")


def test_update_and_remove_keep_colocated_entities_independent() -> None:
    index = SpatialIndex(4)
    for name in ("guard", "desk"):
        index.update(name, (1, 0))
    assert index.nearby((1, 0), 0) == ("desk", "guard")
    for position in ((2, 0), (-1, 0), (-1, 0)):
        index.update("guard", position)
        assert index.nearby(position, 0) == ("guard",)
        assert index.nearby((1, 0), 0) == ("desk",)
    index.remove("guard")
    assert index.nearby((0, 0), 10) == ("desk",)


def test_cone_filters_range_facing_light_and_obstructions() -> None:
    grid = TileGrid(((Tile(Surface.TILE),) * 7,) * 5)
    cone = VisionCone((1, 2), 0, 90, 4)
    index = SpatialIndex(2)
    for name, position in [
        ("near", (2, 2)), ("far", (5, 2)), ("behind", (0, 2)), ("edge", (3, 0)), ("outside", (6, 2)),
    ]:
        index.update(name, position)
    assert index.in_cone(grid, cone) == ("edge", "far", "near")
    assert index.in_cone(grid, cone, lighting=RoomLighting(0.5)) == ("near",)
    assert index.in_cone(grid, cone, closed_doors={(4, 2)}, opaque_furniture={(3, 0)}) == ("near",)


@pytest.mark.parametrize("radius", [-1, float("inf"), float("nan")])
def test_invalid_radius(radius: float) -> None:
    with pytest.raises(ValueError, match="Radius"):
        SpatialIndex().nearby((0, 0), radius)
