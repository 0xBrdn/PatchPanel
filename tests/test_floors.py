from pathlib import Path

import pytest

from patchpanel.core.floors import Building, Campus, Floor, FloorPosition
from patchpanel.core.loader import SchemaError
from patchpanel.core.topology import World, load_world, save_world
from patchpanel.core.world import Room


def test_legacy_map_wraps_all_rooms_on_floor_zero(tmp_path: Path) -> None:
    path = tmp_path / "office.yaml"
    path.write_text("rooms: [{id: hall, name: Hall}, {id: lab, name: Lab}]", encoding="utf-8")
    world = load_world(path)
    assert world.campus == Campus((Building("main", (Floor(0, ("hall", "lab")),)),))


def test_coordinates_distinguish_buildings_and_floors(tmp_path: Path) -> None:
    campus = Campus((
        Building("west", (Floor(-1, ("archive",)), Floor(0, ("office",)))),
        Building("east", (Floor(0, ("lab",)),)),
    ))
    world = World([Room(name, name) for name in ("archive", "office", "lab")], campus=campus)
    assert campus.position_in_room("archive", 2, 3) == FloorPosition("west", -1, 2, 3)
    assert campus.position_in_room("office", 2, 3) == FloorPosition("west", 0, 2, 3)
    assert campus.position_in_room("lab", 2, 3) == FloorPosition("east", 0, 2, 3)
    with pytest.raises(KeyError, match="missing"):
        campus.position_in_room("missing", 2, 3)
    with pytest.raises(SchemaError, match="legacy map format"):
        save_world(world, tmp_path / "campus.yaml")


def test_room_cannot_belong_to_two_floors() -> None:
    with pytest.raises(ValueError, match="Duplicate room assignment: lab"):
        Campus((Building("west", (Floor(0, ("lab",)), Floor(1, ("lab",)))),))


@pytest.mark.parametrize("rooms", [(), ("lab", "unknown")])
def test_world_and_campus_must_agree_on_rooms(rooms: tuple[str, ...]) -> None:
    with pytest.raises(ValueError, match="each world room"):
        World([Room("lab", "Lab")], campus=Campus.single_floor(rooms))
