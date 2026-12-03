from pathlib import Path

import pytest

from patchpanel.core.spatial.grid import Surface, Tile, TileGrid
from patchpanel.core.spatial.lighting import LightSource, RoomLighting
from patchpanel.core.spatial.vision import VisionCone
from patchpanel.core.topology import load_world, save_world


def test_light_falls_off_with_distance_and_saturates_where_sources_overlap() -> None:
    source = LightSource((0, 0), radius_tiles=10, intensity=0.8)
    lighting = RoomLighting(0.1, (source, LightSource((3, 4), 2)))
    assert source.level_at((3, 4)) == pytest.approx(0.4)
    assert lighting.level_at((3, 4)) == 1
    assert lighting.level_at((10, 0)) == 0.1
    assert lighting.level_at((11, 0)) == 0.1


def test_target_room_lighting_modifies_range_and_preserves_occlusion(tmp_path: Path) -> None:
    path = tmp_path / "office.yaml"
    path.write_text("""\
rooms:
  - {id: hall, name: Hall}
  - id: lab
    name: Lab
    lighting:
      ambient: 0.25
      sources: [{position: [4, 0], radius_tiles: 1, intensity: 0.75}]
""", encoding="utf-8")
    world = load_world(path)
    hall, lab = world.rooms
    grid = TileGrid(((Tile(Surface.TILE),) * 5,))
    cone = VisionCone((0, 0), 0, 90, 4)
    assert cone.can_see(grid, (3, 0), lighting=hall.lighting)
    assert cone.can_see(grid, (1, 0), lighting=lab.lighting)
    assert not cone.can_see(grid, (2, 0), lighting=lab.lighting)
    assert cone.can_see(grid, (4, 0), lighting=lab.lighting)
    assert not cone.can_see(grid, (4, 0), lighting=lab.lighting, closed_doors={(2, 0)})
    saved = tmp_path / "saved.yaml"
    save_world(world, saved)
    assert load_world(saved).rooms == world.rooms


@pytest.mark.parametrize("level", [-0.1, 1.1, float("nan")])
def test_invalid_light_levels(level: float) -> None:
    with pytest.raises(ValueError, match="Ambient"):
        RoomLighting(level)
    with pytest.raises(ValueError, match="intensity"):
        LightSource((0, 0), 1, level)


@pytest.mark.parametrize("radius", [0.0, -1.0, float("inf"), float("nan")])
def test_invalid_light_radius(radius: float) -> None:
    with pytest.raises(ValueError, match="radius"):
        LightSource((0, 0), radius)
