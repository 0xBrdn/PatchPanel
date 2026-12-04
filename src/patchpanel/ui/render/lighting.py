from typing import TYPE_CHECKING

import pygame

from patchpanel.core.spatial.grid import Position, Surface, Tile, TileGrid
from patchpanel.core.spatial.vision import VisionCone
from patchpanel.ui.render.tilemap import TILE

if TYPE_CHECKING:
    from patchpanel.ui.room_map import RoomMap


class LightingPass:
    def __init__(self, layout: "RoomMap") -> None:
        self.layout = layout
        self.bounds = pygame.Rect(0, 0, 1, 1).unionall(list(layout.rooms.values()))
        self._mask = pygame.Surface(self.bounds.size)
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

    def draw(self, screen: pygame.Surface, origin: Position, facing: float) -> None:
        cone = VisionCone(self._local(origin), facing, 100, 9)
        closed = {self._local(self.layout.doors[d.id]) for d in self.layout.world.doors
                  if d.locked or d.id not in self.layout.open_doors}
        furniture = {self._local(tile) for tile in self.layout.racks.values()}
        self._mask.fill("white")
        for room in self.layout.world.rooms:
            rect = self.layout.rooms[room.id]
            for y in range(rect.top, rect.bottom):
                for x in range(rect.left, rect.right):
                    tile = self._local((x, y))
                    light = room.lighting.level_at((x - rect.left, y - rect.top))
                    visible = tile == cone.origin or cone.can_see(self.grid, tile, closed_doors=closed,
                                                                 opaque_furniture=furniture)
                    brightness = round(255 * (0.25 + 0.75 * light) * (1 if visible else 0.45))
                    self._mask.set_at(tile, (brightness,) * 3)
        mask = pygame.transform.scale(self._mask, (self.bounds.width * TILE, self.bounds.height * TILE))
        screen.blit(mask, (self.bounds.left * TILE, self.bounds.top * TILE), special_flags=pygame.BLEND_RGB_MULT)
