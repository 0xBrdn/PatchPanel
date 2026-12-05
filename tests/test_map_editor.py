from pathlib import Path

import pytest

from patchpanel.core.editor import MapElement, MapCable, MapDecor, MapDevice, MapDoor, MapEditor, MapRoom, MapTile, NpcRoute
from patchpanel.core.events import PortRef
from patchpanel.core.npc import Role
from patchpanel.core.spatial.grid import Surface, Tile


def office() -> MapEditor:
    editor = MapEditor()
    for element in (
        MapRoom("office", 0, (0, 0), (5, 5)), MapRoom("closet", 0, (5, 0), (3, 5)),
        MapRoom("storage", -1, (0, 0), (3, 3)),
        MapDoor("entry", ("office", "closet"), (5, 2)),
        MapTile("mat", "office", (1, 1), Tile(Surface.CARPET)),
        MapDecor("planter", "office", (0, 0), "plant"),
        MapDevice("pc", "office", (2, 1), "workstation", ("eth0",)),
        MapDevice("sw", "closet", (6, 1), "switch", ("Gi1",)),
        MapCable("patch", (PortRef("pc", "eth0"), PortRef("sw", "Gi1"))),
        NpcRoute("tech", "office", Role.IT_TECHNICIAN, ((1, 2), (3, 2))),
    ):
        editor.place(element)
    return editor


def test_round_trip_preserves_map_and_builds_connected_world(tmp_path: Path) -> None:
    editor = office()
    path = tmp_path / "office.yaml"
    editor.export(path)
    restored = MapEditor.load(path)
    assert restored.document == editor.document
    world = restored.document.validate()
    assert world.cabling.cable_at(PortRef("pc", "eth0")).id == "patch"
    assert world.devices[0].interfaces[0].link_up
    assert [floor.number for floor in world.campus.buildings[0].floors] == [-1, 0]
    assert not restored.undo()


def test_history_preserves_order_and_discards_abandoned_edits() -> None:
    editor = office()
    original = editor.document
    for element in original.elements:
        editor.remove(type(element), element.id)
    assert not editor.document.elements
    for _ in original.elements:
        assert editor.undo()
    assert editor.document == original
    assert editor.redo()
    assert editor.undo()
    editor.place(MapRoom("office", 1, (0, 0), (5, 5)))
    assert not editor.redo()
    assert editor.undo()
    assert editor.document == original


@pytest.mark.parametrize("change", [
    MapCable("patch", (PortRef("pc", "missing"), PortRef("sw", "Gi1"))),
    MapDoor("entry", ("office", "storage"), (1, 1)),
    MapDecor("desk", "office", (4, 4), "desk"),
    NpcRoute("tech", "office", Role.IT_TECHNICIAN, ((1, 2), (5, 0))),
    MapTile("duplicate", "office", (1, 1), Tile(Surface.TILE)),
])
def test_invalid_edit_preserves_previous_export(tmp_path: Path, change: MapElement) -> None:
    editor = office()
    path = tmp_path / "office.yaml"
    editor.export(path)
    original = path.read_bytes()
    editor.place(change)
    with pytest.raises(ValueError):
        editor.export(path)
    assert path.read_bytes() == original
    assert editor.undo()
    assert editor.document == MapEditor.load(path).document
