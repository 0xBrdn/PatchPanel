from dataclasses import dataclass, field

from functools import cache, partial
from pathlib import Path

import pygame

from patchpanel.ad.domain import Domain
from patchpanel.cli.linux.state import ShellState
from patchpanel.core.security.camera import Camera
from patchpanel.core.actor import Actor, Badge, RogueImplant
from patchpanel.core.cabling import EthernetCable
from patchpanel.core.floors import FloorPosition
from patchpanel.core.settings import Accessibility
from patchpanel.core.events import BadgeScanned, DoorAccessed, PortRef
from patchpanel.core.topology import World
from patchpanel.core.world import Door, NetworkInterface, PhysicalDevice, Rack, Room, WallJack
from patchpanel.network.firewall import Firewall
from patchpanel.network.switch import Switch
from patchpanel.ui.render.atlas import SpriteAtlas
from patchpanel.ui.render.culling import visible_cells
from patchpanel.ui.render.device_leds import DeviceLeds, LedState
from patchpanel.ui.render.pipeline import DrawBuffer, Layer
from patchpanel.ui.render.tilemap import TILE, WALL, TilemapRenderer
from patchpanel.ui.render.workstation import ScreenState, draw_screen, screen_state
from patchpanel.ui.theme import ACCENT, BACKGROUND, ERROR, SURFACE, TEXT, WARNING



@cache
def sprite_atlas() -> SpriteAtlas:
    return SpriteAtlas(Path(__file__).resolve().parents[3] / "assets" / "manifest.yaml")


@dataclass
class RoomMap:
    world: World
    rooms: dict[str, pygame.Rect]
    doors: dict[str, tuple[int, int]]
    racks: dict[str, tuple[int, int]]
    jacks: dict[str, tuple[int, int]]

    open_doors: set[str] = field(default_factory=set)

    ios_devices: dict[str, Switch] = field(default_factory=dict)

    host_tiles: dict[str, tuple[int, int]] = field(default_factory=dict)
    linux_hosts: dict[str, ShellState] = field(default_factory=dict)

    domains: list[Domain] = field(default_factory=list)
    firewalls: dict[str, Firewall] = field(default_factory=dict)

    whiteboards: dict[str, tuple[int, int]] = field(default_factory=dict)
    cameras: list[Camera] = field(default_factory=list)

    break_fixtures: dict[str, dict[str, tuple[int, int]]] = field(default_factory=dict)
    _dispensing_until: dict[tuple[str, str], float] = field(default_factory=dict, init=False)
    _reader_feedback: dict[str, tuple[bool, float]] = field(default_factory=dict, init=False)

    accessibility: Accessibility = field(default_factory=Accessibility)

    _tilemap: TilemapRenderer = field(default_factory=TilemapRenderer, init=False, repr=False, compare=False)

    _leds: DeviceLeds = field(init=False, repr=False, compare=False)

    terminal_host: str | None = field(default=None, init=False)
    _workstations: dict[str, PhysicalDevice] = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        self._workstations = {d.id: d for d in self.world.devices if d.kind in ("workstation", "laptop")}
        self.world.cabling.events.subscribe(BadgeScanned, self._access_feedback)
        self.world.cabling.events.subscribe(DoorAccessed, self._access_feedback)
        self._leds = DeviceLeds(self.world.devices, self.world.cabling.events)

    def _access_feedback(self, event: BadgeScanned | DoorAccessed) -> None:
        self._reader_feedback[event.door_id] = event.granted, self.world.clock.sim_time + 2.0

    def reader_result(self, door_id: str) -> bool | None:
        granted, until = self._reader_feedback.get(door_id, (False, 0.0))
        return granted if self.world.clock.sim_time < until else None

    def door_open(self, door: Door) -> bool:
        return (door.id in self.open_doors and not door.locked) or self.reader_result(door.id) is True

    def dispense(self, room: str, fixture: str) -> None:
        self._dispensing_until[room, fixture] = self.world.clock.sim_time + 2.0

    def dispensing(self, room: str, fixture: str) -> bool:
        return self.world.clock.sim_time < self._dispensing_until.get((room, fixture), 0.0)

    def workstation_screen(self, host: str) -> ScreenState | None:
        device = self._workstations.get(host)
        if device is None:
            return None
        return screen_state(device, self.linux_hosts.get(host), self.terminal_host == host)

    def _packet_count(self, port: PortRef) -> int:
        device = self.ios_devices.get(port.owner_id) or self.firewalls.get(port.owner_id)
        if device is None or port.port_id is None:
            return 0
        return device.management.packet_count(port.port_id)

    def ambience_zones(self) -> dict[str, dict[str, tuple[tuple[int, int], ...]]]:
        zones = {}
        for room in self.world.rooms:
            beds = {}
            devices = [d for d in self.world.devices if d.room_id == room.id]
            for cue, kinds in (("server_fans", {"server"}), ("hvac", {"hvac", "crac"})):
                positions = [self.host_tiles.get(d.id) or self.racks.get(d.rack_id) for d in devices if d.kind in kinds]
                if sources := tuple(p for p in positions if p is not None):
                    beds[cue] = sources
            if any(d.kind in {"workstation", "laptop"} for d in devices) or "office" in room.name.casefold():
                beds["open_space_murmur"] = ()
            zones[room.id] = beds
        return zones

    def walkable(self, tile: tuple[int, int]) -> bool:
        for door in self.world.doors:
            if self.doors[door.id] == tile:
                return self.door_open(door)
        return any(bounds.inflate(-2, -2).collidepoint(tile) for bounds in self.rooms.values())

    def draw(self, screen: pygame.Surface) -> None:
        buffer = DrawBuffer()
        self.queue_draw(screen, buffer)
        buffer.render()

    def queue_draw(self, screen: pygame.Surface, buffer: DrawBuffer) -> None:
        now = self.world.clock.sim_time
        self._leds.sample(now, self._packet_count)
        area = visible_cells(screen.get_clip(), TILE)
        buffer.add(Layer.FLOOR, "rooms", partial(self._draw_floor, screen))
        buffer.add(Layer.DECALS, "patch cables", partial(self._draw_cables, screen))
        for room, fixtures in self.break_fixtures.items():
            for kind, (x, y) in fixtures.items():
                if area.collidepoint(x, y):
                    image = sprite_atlas().get(f"office_{kind}" + ("_color_blind_safe" if self.accessibility.color_blind_palette else ""))
                    buffer.add(Layer.OBJECTS, f"{room} {kind}", partial(screen.blit, image, (x * TILE, y * TILE)), y=y)
        for room, (x, y) in self.whiteboards.items():
            rect = pygame.Rect(x * TILE, y * TILE, TILE * 2, TILE)
            if screen.get_clip().colliderect(rect):
                buffer.add(Layer.OBJECTS, f"{room} whiteboard", partial(self._draw_whiteboard, screen, rect), y=y)
        for door in self.world.doors:
            if not area.collidepoint(self.doors[door.id]):
                continue
            buffer.add(Layer.OBJECTS, door.id, partial(self._draw_door, screen, door), y=self.doors[door.id][1])
        for rack in self.world.racks:
            x, y = self.racks[rack.id]
            if not area.collidepoint(x, y):
                continue
            buffer.add(Layer.OBJECTS, rack.id, partial(self._draw_rack, screen, x, y, rack.id, now), y=y)
        for host, (x, y) in self.host_tiles.items():
            if not area.collidepoint(x, y):
                continue
            buffer.add(Layer.OBJECTS, host, partial(self._draw_host, screen, x, y, host, now), y=y)
        for jack in self.world.wall_jacks:
            x, y = self.jacks[jack.id]
            if not area.collidepoint(x, y):
                continue
            buffer.add(Layer.OBJECTS, jack.id, partial(self._draw_jack, screen, x, y), y=y)

    def _draw_cables(self, screen: pygame.Surface) -> None:
        cabling = self.world.cabling
        cables = cabling.connected_cables()
        if not cables:
            return
        positions = dict(self.jacks)
        for owner in (*self.world.devices, *self.world.panels):
            if owner.rack_id in self.racks:
                positions[owner.id] = self.racks[owner.rack_id]
        positions.update(self.host_tiles)
        for cable in cables:
            ends = cabling.ports_for(cable)
            if len(ends) != 2 or any(port.owner_id not in positions for port in ends):
                continue
            start, end = [(x * TILE + TILE // 2, y * TILE + TILE // 2)
                          for x, y in (positions[port.owner_id] for port in ends)]
            if start == end:
                x, y = start
                points = [start, (x + TILE // 2, y + 3), (x + TILE // 2, y + 12), (x, y + 8)]
            else:
                points = [start, ((start[0] + end[0]) // 2, (start[1] + end[1]) // 2 + 5), end]
            pygame.draw.lines(screen, BACKGROUND, False, points, 4)
            pygame.draw.lines(screen, ACCENT, False, points, 2)

    @staticmethod
    def _draw_whiteboard(screen: pygame.Surface, rect: pygame.Rect) -> None:
        pygame.draw.rect(screen, TEXT, rect.inflate(-4, -4))
        pygame.draw.rect(screen, WALL, rect.inflate(-4, -4), 2)
        left = (rect.left + 12, rect.centery)
        for right in ((rect.right - 12, rect.top + 10), (rect.right - 12, rect.bottom - 10)):
            pygame.draw.line(screen, WALL, left, right)
            pygame.draw.circle(screen, WALL, right, 2)
        pygame.draw.circle(screen, WALL, left, 3)

    def _draw_floor(self, screen: pygame.Surface) -> None:
        self._tilemap.update((self.rooms[room.id] for room in self.world.rooms),
                             (self.doors[door.id] for door in self.world.doors))
        self._tilemap.draw(screen)

    def _draw_door(self, screen: pygame.Surface, door: Door) -> None:
        x, y = self.doors[door.id]
        rect = pygame.Rect(x * TILE, y * TILE, TILE, TILE)
        screen.fill(SURFACE, rect)
        cx, cy = rect.center
        if door.locked and not self.door_open(door):
            pygame.draw.rect(screen, WARNING, (cx - 5, cy - 9, 10, 12), 2, 4)
            pygame.draw.rect(screen, WARNING, (cx - 8, cy - 2, 16, 11), border_radius=2)
        elif not self.door_open(door):
            pygame.draw.lines(screen, ACCENT, False, [(cx - 8, cy), (cx - 2, cy + 6), (cx + 9, cy - 6)], 3)

        if door.locked or door.controller is not None:
            reader = sprite_atlas().get("facility_badge_reader_color_blind_safe" if self.accessibility.color_blind_palette else "facility_badge_reader", (12, 12))
            screen.blit(reader, (rect.right - 12, rect.top))
            result = self.reader_result(door.id)
            color = WARNING if result is None else ACCENT if result else ERROR
            screen.fill(color, (rect.right - 8, rect.top + 3, 4, 3))

    def _draw_rack(self, screen: pygame.Surface, x: int, y: int, rack_id: str, now: float) -> None:
        frame = pygame.Rect(x * TILE + 3, y * TILE + 1, TILE - 6, TILE - 2)
        pygame.draw.rect(screen, BACKGROUND, frame)
        pygame.draw.rect(screen, TEXT, frame, 2)
        for offset in (7, 14, 21):
            screen.fill(WALL, (frame.left + 4, frame.top + offset, frame.width - 8, 3))

        ports = self._leds.rack_ports.get(rack_id, [])
        self._draw_port_leds(screen, frame.left + 4, frame.top + 6, ports, now)
        state = max((self._leds.state(port, now) for port in ports), default=LedState.OFF)
        color = ERROR if self._leds.alert_lit(0 if self.accessibility.reduced_flashing else now) else (WALL, ACCENT, WARNING)[state]
        screen.fill(color, (frame.right - 6, frame.bottom - 5, 3, 2))

    def _draw_port_leds(self, screen: pygame.Surface, x: int, y: int, ports: list[PortRef], now: float) -> None:
        for index, port in enumerate(ports[:48]):
            row, column = divmod(index, 8)
            color = (WALL, ACCENT, WARNING)[self._leds.state(port, now)]
            screen.fill(color, (x + column * 2, y + row * 2, 1, 1))

    def _draw_host(self, screen: pygame.Surface, x: int, y: int, host: str, now: float) -> None:
        display = pygame.Rect(x * TILE + 3, y * TILE + 4, TILE - 6, TILE - 13)
        screen.fill(BACKGROUND, display)
        pygame.draw.rect(screen, ACCENT, display, 2)
        state = self.workstation_screen(host)
        if state is not None:
            draw_screen(screen, display.inflate(-4, -4), state)
        self._draw_port_leds(screen, display.left + 3, display.top + 3, self._leds.device_ports.get(host, []), now)
        screen.fill(TEXT, (display.centerx - 5, display.bottom + 2, 10, 3))

    @staticmethod
    def _draw_jack(screen: pygame.Surface, x: int, y: int) -> None:
        plate = pygame.Rect(x * TILE + 7, y * TILE + 7, 18, 18)
        screen.fill(TEXT, plate)
        screen.fill(BACKGROUND, plate.inflate(-6, -8))


def example_map() -> RoomMap:
    world = World(
        rooms=[Room("office", "Office"), Room("closet", "Network closet")],
        doors=[Door("closet-door", "office", "closet", locked=True)],
        racks=[Rack("rack", "closet"), Rack("office-rack", "office")],
        wall_jacks=[WallJack("jack", "office"), WallJack("desk-jack", "office")],
        actors=[Actor("player", "office", (10, 10), [EthernetCable("patch-lead"), Badge("staff", 1), RogueImplant("implant")])],
        devices=[
            PhysicalDevice("switch", "switch", "closet", "rack", [NetworkInterface("Gi0/1", 1000)]),
            PhysicalDevice("router", "router", "office", "office-rack", [NetworkInterface("Gi0/0", 1000)]),
            PhysicalDevice("desk-pc", "workstation", "office", interfaces=[
                NetworkInterface("eth0", 1000, "02:00:00:00:00:10"),
            ]),
        ],
    )
    directory = Domain("office.example")
    office = directory.add_ou("Office")
    directory.add_group("Operators", office)
    return RoomMap(
        world,
        domains=[directory],
        cameras=[
            Camera("office-camera", FloorPosition("main", 0, 4, 6), 15, 80, 10, 30),
            Camera("closet-camera", FloorPosition("main", 0, 25, 6), 135, 70, 7),
        ],
        break_fixtures={"office": {"coffee_machine": (5, 5), "vending_machine": (14, 14)}},
        whiteboards={"office": (10, 4)},
        rooms={"office": pygame.Rect(2, 4, 16, 12), "closet": pygame.Rect(17, 4, 11, 12)},
        doors={"closet-door": (17, 10)},
        racks={"rack": (24, 7), "office-rack": (5, 7)},
        host_tiles={"desk-pc": (13, 7)},
        jacks={"jack": (8, 4), "desk-jack": (4, 15)},
    )
