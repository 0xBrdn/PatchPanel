from pathlib import Path

import pygame

from patchpanel.core.actor import Actor
from patchpanel.core.editor import (
    MapCable,
    MapDecor,
    MapDevice,
    MapDoor,
    MapEditor,
    MapElement,
    MapRoom,
    MapTile,
    NpcRoute,
)
from patchpanel.core.events import PortRef
from patchpanel.core.npc import Role
from patchpanel.core.spatial.grid import Position, Surface, Tile, TileGrid
from patchpanel.core.spatial.pathfinding import find_path
from patchpanel.ui.room_map import sprite_atlas
from patchpanel.ui.theme import ACCENT, BACKGROUND, SURFACE, TEXT, WARNING

CELL = 26
ORIGIN = (180, 34)
TOOLS = ("Room", "Door", "Carpet", "Plant", "Workstation", "Cable", "NPC route", "Erase")
ACTIONS = ("Undo", "Redo", "Floor down", "Floor up", "Save YAML", "Play-test")
HINTS = (
    "Click opposite room corners.",
    "Click the boundary between two rooms.",
    "Click a room tile.",
    "Click a room tile.",
    "Click a room tile.",
    "Click two workstations.",
    "Click the start and end of a patrol.",
    "Click an element to remove it.",
)


class EditorScreen:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.model = MapEditor.load(path) if path.exists() else MapEditor()
        self.floor = 0
        self.tool = "Room"
        self.anchor: Position | None = None
        self.notice = ""

    def visible(self) -> list[MapElement]:
        elements = self.model.document.elements
        rooms = {e.id for e in elements if isinstance(e, MapRoom) and e.floor == self.floor}
        devices = {e.id for e in elements if isinstance(e, MapDevice) and e.room in rooms}
        result = []
        for e in elements:
            if isinstance(e, MapRoom):
                shown = e.id in rooms
            elif isinstance(e, MapDoor):
                shown = all(room in rooms for room in e.rooms)
            elif isinstance(e, MapCable):
                shown = all(port.owner_id in devices for port in e.ports)
            else:
                shown = e.room in rooms
            if shown:
                result.append(e)
        return result

    def place(self, point: Position) -> None:
        elements = self.visible()
        rooms = [e for e in elements if isinstance(e, MapRoom)]
        room = next((r for r in rooms if r.contains(point)), None)
        devices = {e.position: e for e in elements if isinstance(e, MapDevice)}
        ids = {e.id for e in self.model.document.elements}
        prefix = self.tool.lower().replace(" ", "-")
        number = 1
        while f"{prefix}-{number}" in ids:
            number += 1
        name = f"{prefix}-{number}"
        start = self.anchor
        if self.tool == "Erase":
            for e in reversed(elements):
                if isinstance(e, MapRoom):
                    hit = e.contains(point)
                elif isinstance(e, NpcRoute):
                    hit = point in e.waypoints
                elif isinstance(e, MapCable):
                    hit = point in devices and any(p.owner_id == devices[point].id for p in e.ports)
                else:
                    hit = point == e.position
                if hit:
                    self.model.remove(type(e), e.id)
                    return
            return
        if self.tool == "Door":
            neighbors = [r.id for r in rooms if r.touches(point)]
            if len(neighbors) != 2:
                raise ValueError("Choose a boundary shared by two rooms.")
            self.model.place(MapDoor(name, (neighbors[0], neighbors[1]), point))
            return
        if self.tool != "Room" and room is None:
            raise ValueError("Choose a tile inside a room.")
        if self.tool == "Cable" and point not in devices:
            raise ValueError("Choose a workstation.")
        if self.tool in ("Room", "Cable", "NPC route") and start is None:
            self.anchor = point
            return
        if self.tool == "Room":
            x, y = start
            area = pygame.Rect(min(x, point[0]), min(y, point[1]), abs(x - point[0]) + 1, abs(y - point[1]) + 1)
            if any(area.colliderect(pygame.Rect(r.origin, r.size)) for r in rooms):
                raise ValueError("Rooms on this floor must not overlap.")
            self.model.place(MapRoom(name, self.floor, area.topleft, area.size))
        elif self.tool == "Cable":
            if start == point:
                raise ValueError("Choose a different workstation.")
            occupied = {p for e in self.model.document.elements if isinstance(e, MapCable) for p in e.ports}
            ports = []
            for device in (devices[start], devices[point]):
                port = next((p for p in (PortRef(device.id, n) for n in device.ports) if p not in occupied), None)
                if port is None:
                    raise ValueError(f"No free port on {device.id}.")
                ports.append(port)
            self.model.place(MapCable(name, (ports[0], ports[1])))
        elif self.tool == "NPC route":
            if not room.contains(start):
                raise ValueError("Both patrol points must be in the same room.")
            self.model.place(NpcRoute(name, room.id, Role.EMPLOYEE, (start, point)))
        elif self.tool == "Carpet":
            self.model.place(
                MapTile(f"tile-{self.floor}-{point[0]}-{point[1]}", room.id, point, Tile(Surface.CARPET))
            )
        elif self.tool == "Plant":
            self.model.place(MapDecor(name, room.id, point, "plant"))
        elif self.tool == "Workstation":
            if point in devices:
                raise ValueError("This tile already has a workstation.")
            self.model.place(MapDevice(name, room.id, point, "workstation", ("eth0", "eth1")))
        self.anchor = None

    def draw(self, screen: pygame.Surface, font: pygame.font.Font, *, testing: bool = False) -> None:
        screen.fill(BACKGROUND)
        elements = self.visible()

        def cell(point: Position) -> pygame.Rect:
            return pygame.Rect(ORIGIN[0] + point[0] * CELL, ORIGIN[1] + point[1] * CELL, CELL, CELL)

        screen.blit(font.render(f"Floor {self.floor}", True, TEXT), (ORIGIN[0], 8))
        for index, label in enumerate(() if testing else TOOLS + ACTIONS):
            rect = pygame.Rect(10, 12 + index * 36, 155, 32)
            screen.fill(ACCENT if label == self.tool else SURFACE, rect)
            screen.blit(font.render(label, True, BACKGROUND if label == self.tool else TEXT), (18, rect.y + 6))
        cols, rows = grid_size(screen)
        grid = pygame.Rect(ORIGIN, (cols * CELL, rows * CELL))
        screen.set_clip(grid)
        for e in elements:
            if isinstance(e, MapRoom):
                screen.fill(
                    (54, 70, 76), pygame.Rect(cell(e.origin).topleft, (e.size[0] * CELL, e.size[1] * CELL))
                )
        for x in range(cols + 1):
            pygame.draw.line(screen, SURFACE, cell((x, 0)).topleft, cell((x, rows)).topleft)
        for y in range(rows + 1):
            pygame.draw.line(screen, SURFACE, cell((0, y)).topleft, cell((cols, y)).topleft)
        devices = {e.id: e for e in elements if isinstance(e, MapDevice)}
        for e in elements:
            if isinstance(e, MapTile):
                screen.fill((110, 93, 82), cell(e.position).inflate(-2, -2))
            elif isinstance(e, MapCable):
                pygame.draw.line(screen, ACCENT, *(cell(devices[p.owner_id].position).center for p in e.ports), 2)
            elif isinstance(e, MapDoor):
                pygame.draw.rect(screen, WARNING, cell(e.position).inflate(-8, -4), 2)
            elif isinstance(e, MapDecor):
                screen.blit(sprite_atlas().get("office_" + e.decor_id, (CELL, CELL)), cell(e.position))
            elif isinstance(e, MapDevice):
                pygame.draw.rect(screen, TEXT, cell(e.position).inflate(-8, -10), 2)
            elif isinstance(e, NpcRoute) and not testing:
                points = [cell(p).center for p in e.waypoints]
                if len(points) > 1:
                    pygame.draw.lines(screen, WARNING, False, points, 2)
                pygame.draw.circle(screen, WARNING, points[0], 4)
        if self.anchor is not None:
            pygame.draw.rect(screen, ACCENT, cell(self.anchor), 2)
        screen.set_clip(None)
        hint = "Arrow keys to walk. Esc to return." if testing else self.notice or HINTS[TOOLS.index(self.tool)]
        screen.blit(font.render(hint, True, TEXT), (ORIGIN[0], screen.get_height() - 34))

    def play_test(self, screen: pygame.Surface, font: pygame.font.Font) -> bool:
        world = self.model.document.validate()
        elements = self.visible()
        rooms = [e for e in elements if isinstance(e, MapRoom)]
        cols, rows = grid_size(screen)
        tiles = {e.position: e.tile for e in elements if isinstance(e, MapTile)}
        blocked = {e.position for e in elements if isinstance(e, MapDecor)}
        floor_tile = Tile(Surface.CONCRETE)
        wall = Tile(Surface.CONCRETE, blocks_movement=True)

        def tile_at(point: Position) -> Tile:
            if point in blocked or not any(room.contains(point) for room in rooms):
                return wall
            return tiles.get(point, floor_tile)

        grid = TileGrid(tuple(tuple(tile_at((x, y)) for x in range(cols)) for y in range(rows)))
        spawn = next(
            ((x, y) for y in range(rows) for x in range(cols) if not grid.tile_at(x, y).blocks_movement), None
        )
        if spawn is None:
            raise ValueError("Add a walkable room on this floor.")
        player = Actor("player", next(r.id for r in rooms if r.contains(spawn)), spawn)
        routes = {e.id: e for e in elements if isinstance(e, NpcRoute)}
        targets = dict.fromkeys(routes, 0)
        doors = {e.position: e for e in elements if isinstance(e, MapDoor)}
        clock = pygame.time.Clock()
        directions = {pygame.K_LEFT: (-1, 0), pygame.K_RIGHT: (1, 0), pygame.K_UP: (0, -1), pygame.K_DOWN: (0, 1)}
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return False
                if event.type != pygame.KEYDOWN:
                    continue
                if event.key == pygame.K_ESCAPE:
                    return True
                if event.key in directions:
                    dx, dy = directions[event.key]
                    dest = player.position[0] + dx, player.position[1] + dy
                    room = next((r for r in rooms if r.contains(dest)), None)
                    if room and grid.contains(*dest) and not grid.tile_at(*dest).blocks_movement:
                        if room.id == player.room_id:
                            player.step(dest, grid, world.cabling.events)
                        else:
                            door = doors.get(dest) or doors.get(player.position)
                            if door and set(door.rooms) == {room.id, player.room_id}:
                                player.move_through(
                                    next(d for d in world.doors if d.id == door.id), dest, world.cabling.events
                                )
            world.clock.advance()
            self.draw(screen, font, testing=True)
            for actor in world.actors:
                if actor.id not in routes:
                    continue
                points = routes[actor.id].waypoints
                if world.clock.tick % 12 == 0:
                    if actor.position == points[targets[actor.id]]:
                        targets[actor.id] = (targets[actor.id] + 1) % len(points)
                    path = find_path(grid, actor.position, points[targets[actor.id]])
                    if len(path) > 1:
                        actor.step(path[1], grid, world.cabling.events)
                pygame.draw.circle(screen, WARNING, center(actor.position), 6)
            pygame.draw.circle(screen, ACCENT, center(player.position), 8)
            pygame.display.flip()
            clock.tick(60)


def center(point: Position) -> Position:
    return ORIGIN[0] + point[0] * CELL + CELL // 2, ORIGIN[1] + point[1] * CELL + CELL // 2


def grid_size(screen: pygame.Surface) -> Position:
    return (screen.get_width() - ORIGIN[0]) // CELL, (screen.get_height() - ORIGIN[1] - 42) // CELL


def run_editor(screen: pygame.Surface, font: pygame.font.Font, path: Path) -> bool:
    editor = EditorScreen(path)
    while True:
        editor.draw(screen, font)
        pygame.display.flip()
        event = pygame.event.wait()
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            if editor.anchor is None:
                return True
            editor.anchor = None
            continue
        if event.type != pygame.MOUSEBUTTONDOWN or event.button != 1:
            continue
        x, y = event.pos
        editor.notice = ""
        try:
            if x >= ORIGIN[0] and y >= ORIGIN[1]:
                point = (x - ORIGIN[0]) // CELL, (y - ORIGIN[1]) // CELL
                if pygame.Rect((0, 0), grid_size(screen)).collidepoint(point):
                    editor.place(point)
                continue
            index, offset = divmod(y - 12, 36)
            labels = TOOLS + ACTIONS
            if not (10 <= x < 165 and 0 <= index < len(labels) and offset < 32):
                continue
            label = labels[index]
            editor.anchor = None
            if label in TOOLS:
                editor.tool = label
            elif label == "Undo":
                editor.model.undo()
            elif label == "Redo":
                editor.model.redo()
            elif label in ("Floor up", "Floor down"):
                editor.floor += 1 if label == "Floor up" else -1
            elif label == "Save YAML":
                path.parent.mkdir(parents=True, exist_ok=True)
                editor.model.export(path)
                editor.notice = f"Saved {path.name}"
            elif not editor.play_test(screen, font):
                return False
        except (ValueError, OSError) as exc:
            editor.notice = str(exc)
