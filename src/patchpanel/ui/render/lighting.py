from functools import lru_cache
from math import atan2, ceil, degrees
from typing import TYPE_CHECKING

import pygame

from patchpanel.core.npc import NPC
from patchpanel.core.security.camera import CameraState
from patchpanel.core.spatial.grid import Position, Surface, Tile, TileGrid
from patchpanel.core.spatial.vision import VisionCone
from patchpanel.ui.render.culling import visible_cells
from patchpanel.ui.render.tilemap import TILE

from patchpanel.ui.render.workstation import GLOW

if TYPE_CHECKING:
    from patchpanel.ui.room_map import RoomMap


@lru_cache(maxsize=6)
def _glow(color: tuple[int, int, int], radius: int) -> pygame.Surface:
    glow = pygame.Surface((radius * 2 + 1, radius * 2 + 1))
    for r in range(radius, 0, -1):
        intensity = (1 - (r - 1) / radius) ** 2
        pygame.draw.circle(glow, tuple(round(v * intensity) for v in color), (radius, radius), r)
    return glow


class LightingPass:
    def __init__(self, layout: "RoomMap") -> None:
        self.layout = layout
        self.debug_cones = False
        self._headings: dict[str, tuple[Position, float]] = {}
        self.bounds = pygame.Rect(0, 0, 1, 1).unionall(list(layout.rooms.values()))
        self._mask_key: tuple[object, ...] = ()
        self._shadow: pygame.Surface | None = None
        openings = set(layout.doors.values())
        interiors = [rect.inflate(-2, -2) for rect in layout.rooms.values()]
        clear = Tile(Surface.TILE)
        opaque = Tile(Surface.TILE, blocks_sight=True)
        self.grid = TileGrid(tuple(tuple(
            clear if (x, y) in openings or any(rect.collidepoint(x, y) for rect in interiors) else opaque
            for x in range(self.bounds.left, self.bounds.right))
            for y in range(self.bounds.top, self.bounds.bottom)))

    def _local(self, tile: Position) -> Position:
        return tile[0] - self.bounds.left, tile[1] - self.bounds.top

    def draw(self, screen: pygame.Surface, origin: Position, facing: float, *, alarm: bool = False) -> None:
        cone = VisionCone(self._local(origin), facing, 100, 9)
        closed = {self._local(self.layout.doors[d.id]) for d in self.layout.world.doors
                  if not self.layout.door_open(d)}
        furniture = {self._local(tile) for tile in self.layout.racks.values()}
        area = visible_cells(screen.get_clip(), TILE).inflate(2, 2).clip(self.bounds)
        if not area.width or not area.height:
            return
        key = (tuple(area), cone, closed, furniture, tuple(r.lighting for r in self.layout.world.rooms))
        if self._shadow is None or self._mask_key != key:
            self._shadow = self._shadow_mask(area, cone, closed, furniture)
            self._mask_key = key
        screen.blit(self._shadow, (area.left * TILE, area.top * TILE), special_flags=pygame.BLEND_RGB_MULT)
        self._draw_glows(screen, alarm)
        self._draw_cones(screen, closed, furniture)

    def _shadow_mask(self, area: pygame.Rect, cone: VisionCone, closed: set[Position],
                     furniture: set[Position]) -> pygame.Surface:
        mask = pygame.Surface(area.size)
        mask.fill("white")
        for room in self.layout.world.rooms:
            rect = self.layout.rooms[room.id]
            visible_rect = rect.clip(area)
            for y in range(visible_rect.top, visible_rect.bottom):
                for x in range(visible_rect.left, visible_rect.right):
                    tile = self._local((x, y))
                    light = room.lighting.level_at((x - rect.left, y - rect.top))
                    visible = tile == cone.origin or cone.can_see(self.grid, tile, closed_doors=closed,
                                                                 opaque_furniture=furniture)
                    brightness = round(255 * (0.25 + 0.75 * light) * (1 if visible else 0.45))
                    mask.set_at((x - area.left, y - area.top), (brightness,) * 3)
        penumbra = pygame.transform.scale(mask, (area.width * 4, area.height * 4))
        return pygame.transform.smoothscale(penumbra, (area.width * TILE, area.height * TILE))

    def _draw_glows(self, screen: pygame.Surface, alarm: bool) -> None:
        layout = self.layout
        old_clip = screen.get_clip()
        pulse = alarm and (layout.accessibility.reduced_flashing or int(layout.world.clock.sim_time * 2) % 2 == 0)
        try:
            for device in layout.world.devices:
                tile = layout.host_tiles.get(device.id) or layout.racks.get(device.rack_id)
                if tile is None:
                    continue
                x, y = tile
                room = layout.rooms[device.room_id]
                clip = pygame.Rect(room.x * TILE, room.y * TILE, room.width * TILE, room.height * TILE)
                screen.set_clip(old_clip.clip(clip))
                active = any(port.admin_up and port.link_up for port in device.interfaces)
                if pulse:
                    color = (51, 30, 42) if layout.accessibility.color_blind_palette else (70, 5, 3)
                    radius = TILE * 2
                elif device.kind in ("workstation", "laptop"):
                    glow = GLOW.get(layout.workstation_screen(device.id))
                    if glow is None:
                        continue
                    color, radius = glow, TILE
                elif active:
                    color, radius = (3, 35, 12), TILE // 2
                else:
                    continue
                screen.blit(_glow(color, radius), (x * TILE + TILE // 2 - radius, y * TILE + TILE // 2 - radius),
                            special_flags=pygame.BLEND_RGB_ADD)
        finally:
            screen.set_clip(old_clip)

    def _draw_cones(self, screen: pygame.Surface, closed: set[Position], furniture: set[Position]) -> None:
        cones = []
        for actor in self.layout.world.actors:
            if not isinstance(actor, NPC) or actor.in_transit:
                continue
            position = actor.position
            previous, heading = self._headings.get(actor.id, (position, 0.0))
            if previous != position:
                heading = degrees(atan2(position[1] - previous[1], position[0] - previous[0]))
            self._headings[actor.id] = position, heading
            if self.debug_cones:
                cones.append((VisionCone(position, heading, 90, 6), (64, 40, 4)))
        if not self.debug_cones:
            return
        for camera in self.layout.cameras:
            if camera.state == CameraState.ONLINE:
                cones.append((camera.cone_at(self.layout.world.clock.tick), (4, 35, 64)))
        for cone, color in cones:
            x, y = cone.origin
            radius = ceil(cone.range_tiles)
            local_cone = VisionCone(self._local(cone.origin), cone.facing_degrees, cone.fov_degrees, cone.range_tiles)
            area = visible_cells(screen.get_clip(), TILE).clip(self.bounds).clip(
                pygame.Rect(x - radius, y - radius, 2 * radius + 1, 2 * radius + 1))
            for ty in range(area.top, area.bottom):
                for tx in range(area.left, area.right):
                    if local_cone.can_see(self.grid, self._local((tx, ty)), closed_doors=closed,
                                          opaque_furniture=furniture):
                        screen.fill(color, (tx * TILE, ty * TILE, TILE, TILE), special_flags=pygame.BLEND_RGB_ADD)
