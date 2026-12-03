from pathlib import Path

import pytest

from patchpanel.core.loader import SchemaError
from patchpanel.core.spatial.grid import Surface, Tile
from patchpanel.core.topology import load_world, save_world


def write_map(path: Path, rows: str) -> None:
    path.write_text(
        "schema_version: 2\nrooms: []\ncampus:\n  buildings:\n    - id: main\n"
        "      floors:\n        - number: 0\n          room_ids: []\n"
        f"          grid:\n            rows: {rows}\n",
        encoding="utf-8",
    )


def test_map_round_trip_preserves_surfaces_and_collision_layers(tmp_path: Path) -> None:
    path = tmp_path / "office.yaml"
    write_map(path, """[
      [{surface: tile}, {surface: carpet, blocks_sight: true}, {surface: concrete}],
      [{surface: metal_grating, blocks_movement: true}, {surface: raised_floor},
       {surface: concrete, blocks_movement: true, blocks_sight: true}]]""")
    world = load_world(path)
    grid = world.campus.buildings[0].floors[0].grid
    assert (grid.width, grid.height) == (3, 2)
    assert grid.tile_at(0, 0) == Tile(Surface.TILE)
    assert grid.tile_at(1, 0) == Tile(Surface.CARPET, blocks_sight=True)
    assert grid.tile_at(0, 1) == Tile(Surface.METAL_GRATING, blocks_movement=True)
    assert grid.tile_at(1, 1) == Tile(Surface.RAISED_FLOOR)
    assert grid.tile_at(2, 1) == Tile(Surface.CONCRETE, blocks_movement=True, blocks_sight=True)
    for x, y in ((-1, 0), (0, -1), (3, 0), (0, 2)):
        with pytest.raises(IndexError):
            grid.tile_at(x, y)
    saved = tmp_path / "saved.yaml"
    save_world(world, saved)
    assert load_world(saved) == world


@pytest.mark.parametrize("rows", [
    "[]", "[[]]", "[[{surface: tile}], []]", "[[{surface: unknown}]]",
    "[[{surface: tile, blocks_movement: 'false'}]]",
])
def test_invalid_grid_reports_map_path(tmp_path: Path, rows: str) -> None:
    path = tmp_path / "invalid.yaml"
    write_map(path, rows)
    with pytest.raises(SchemaError, match="invalid.yaml"):
        load_world(path)
