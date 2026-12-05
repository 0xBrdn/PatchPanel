from dataclasses import dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Annotated, Self

import msgspec
import yaml

from patchpanel.core.assets import NonBlank
from patchpanel.core.decor import load_decor_catalog
from patchpanel.core.events import PortRef
from patchpanel.core.loader import load_yaml
from patchpanel.core.npc import Role
from patchpanel.core.spatial.grid import Position, Tile
from patchpanel.core.topology import World, restore_world


class Element(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    id: NonBlank


class MapRoom(Element, tag="room"):
    floor: int
    origin: Position
    size: tuple[Annotated[int, msgspec.Meta(gt=0)], Annotated[int, msgspec.Meta(gt=0)]]

    def contains(self, point: Position) -> bool:
        x, y = self.origin
        width, height = self.size
        return x <= point[0] < x + width and y <= point[1] < y + height

    def touches(self, point: Position) -> bool:
        x, y = point
        return any(self.contains(neighbor) for neighbor in (point, (x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))


class MapDoor(Element, tag="door"):
    rooms: tuple[str, str]
    position: Position


class MapTile(Element, tag="tile"):
    room: str
    position: Position
    tile: Tile


class MapDecor(Element, tag="decor"):
    room: str
    position: Position
    decor_id: NonBlank


class MapDevice(Element, tag="device"):
    room: str
    position: Position
    kind: NonBlank
    ports: tuple[NonBlank, ...]


class MapCable(Element, tag="cable"):
    ports: tuple[PortRef, PortRef]


class NpcRoute(Element, tag="npc_route"):
    room: str
    role: Role
    waypoints: Annotated[tuple[Position, ...], msgspec.Meta(min_length=1)]


type MapElement = MapRoom | MapDoor | MapTile | MapDecor | MapDevice | MapCable | NpcRoute


class MapDocument(msgspec.Struct, forbid_unknown_fields=True, frozen=True):
    elements: tuple[MapElement, ...]

    def validate(self) -> World:
        rooms = {e.id: e for e in self.elements if isinstance(e, MapRoom)}
        if not rooms:
            raise ValueError("A map needs at least one room")
        if len({(type(e), e.id) for e in self.elements}) != len(self.elements):
            raise ValueError("Duplicate map element ID")
        doors, devices, cables, actors = [], [], [], []
        tiles: set[tuple[int, Position]] = set()
        catalog = {}
        for element in self.elements:
            if isinstance(element, MapRoom):
                continue
            if isinstance(element, MapCable):
                cables.append({"id": element.id, "ports": msgspec.to_builtins(element.ports)})
                continue
            if isinstance(element, MapDoor):
                a, b = (rooms.get(key) for key in element.rooms)
                if a is None or b is None or a.floor != b.floor:
                    raise ValueError(f"Door {element.id} needs two rooms on the same floor")
                if not (a.touches(element.position) and b.touches(element.position)):
                    raise ValueError(f"Door {element.id} must touch both rooms")
                doors.append({"id": element.id, "room_a_id": a.id, "room_b_id": b.id})
                continue
            room = rooms.get(element.room)
            points = element.waypoints if isinstance(element, NpcRoute) else (element.position,)
            if room is None or not all(room.contains(point) for point in points):
                raise ValueError(f"{element.id} must lie inside room {element.room}")
            if isinstance(element, MapTile):
                location = room.floor, element.position
                if location in tiles:
                    raise ValueError(f"Duplicate tile at {location}")
                tiles.add(location)
            elif isinstance(element, MapDecor):
                if not catalog:
                    for path in sorted((Path(__file__).resolve().parents[4] / "assets/decor").glob("*.yaml")):
                        catalog.update(load_decor_catalog(path))
                decor = catalog.get(element.decor_id)
                if decor is None:
                    raise ValueError(f"Unknown decor: {element.decor_id}")
                x, y = element.position
                w, h = decor.footprint
                if not room.contains((x + w - 1, y + h - 1)):
                    raise ValueError(f"Decor {element.id} exceeds room bounds")
            elif isinstance(element, MapDevice):
                devices.append({"id": element.id, "kind": element.kind, "room_id": room.id,
                                "interfaces": [{"id": port, "speed_mbps": 1000} for port in element.ports]})
            elif isinstance(element, NpcRoute):
                actors.append({"id": element.id, "role": element.role.value,
                               "room_id": room.id, "position": element.waypoints[0]})
        floors = [{"number": number, "room_ids": [r.id for r in rooms.values() if r.floor == number]}
                  for number in sorted({r.floor for r in rooms.values()})]
        return restore_world({"rooms": [{"id": key, "name": key} for key in rooms],
                              "doors": doors, "devices": devices, "cables": cables, "actors": actors,
                              "campus": {"buildings": [{"id": "main", "floors": floors}]}})


@dataclass(frozen=True)
class _Edit:
    index: int
    before: MapElement | None
    after: MapElement | None


class MapEditor:
    def __init__(self) -> None:
        self._elements: list[MapElement] = []
        self._undo: list[_Edit] = []
        self._redo: list[_Edit] = []

    @property
    def document(self) -> MapDocument:
        return MapDocument(tuple(self._elements))

    def _apply(self, index: int, old: MapElement | None, new: MapElement | None) -> None:
        if old is not None:
            self._elements.pop(index)
        if new is not None:
            self._elements.insert(index, new)

    def _edit(self, edit: _Edit) -> None:
        self._apply(edit.index, edit.before, edit.after)
        self._undo.append(edit)
        self._redo.clear()

    def place(self, element: MapElement) -> None:
        for index, old in enumerate(self._elements):
            if type(old) is type(element) and old.id == element.id:
                if old != element:
                    self._edit(_Edit(index, old, element))
                return
        self._edit(_Edit(len(self._elements), None, element))

    def remove(self, kind: type[MapElement], element_id: str) -> None:
        for index, element in enumerate(self._elements):
            if type(element) is kind and element.id == element_id:
                self._edit(_Edit(index, element, None))
                return
        raise KeyError(element_id)

    def undo(self) -> bool:
        if not self._undo:
            return False
        edit = self._undo.pop()
        self._apply(edit.index, edit.after, edit.before)
        self._redo.append(edit)
        return True

    def redo(self) -> bool:
        if not self._redo:
            return False
        edit = self._redo.pop()
        self._apply(edit.index, edit.before, edit.after)
        self._undo.append(edit)
        return True

    @classmethod
    def load(cls, path: Path) -> Self:
        document = msgspec.convert(load_yaml(path), MapDocument)
        document.validate()
        editor = cls()
        editor._elements.extend(document.elements)
        return editor

    def export(self, path: Path) -> None:
        data = {"schema_version": 2, **msgspec.to_builtins(self.document)}
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete_on_close=False) as pending:
            yaml.safe_dump(data, pending, sort_keys=False)
            pending.close()
            candidate = Path(pending.name)
            self.load(candidate)
            candidate.replace(path)
