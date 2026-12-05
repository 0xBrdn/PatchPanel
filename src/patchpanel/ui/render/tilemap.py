from collections import defaultdict
from collections.abc import Iterable

import pygame

from patchpanel.ui.render.atlas import SpriteAtlas
from patchpanel.ui.render.culling import visible_cells
from patchpanel.ui.theme import BACKGROUND, SURFACE

TILE = 32
WALL = (78, 89, 101)
_CHUNK = 8
_NEIGHBORS = ((0, -1), (1, 0), (0, 1), (-1, 0))
type TilePosition = tuple[int, int]
type ChunkTiles = dict[TilePosition, int]


class TilemapRenderer:
    def __init__(self) -> None:
        self._safe_atlas: SpriteAtlas | None = None
        self._layout: tuple[tuple[tuple[int, int, int, int], ...], frozenset[TilePosition]] | None = None
        self._tiles: dict[TilePosition, ChunkTiles] = {}
        self._chunks: dict[TilePosition, pygame.Surface] = {}

    def update(self, rooms: Iterable[pygame.Rect], doors: Iterable[TilePosition]) -> None:
        bounds = tuple((r.x, r.y, r.width, r.height) for r in rooms)
        openings = frozenset(doors)
        if self._layout == (bounds, openings):
            return
        floor: set[TilePosition] = set()
        walls: set[TilePosition] = set()
        for left, top, width, height in bounds:
            for y in range(top, top + height):
                for x in range(left, left + width):
                    floor.add((x, y))
                    if x in (left, left + width - 1) or y in (top, top + height - 1):
                        walls.add((x, y))
                    else:
                        walls.discard((x, y))
        walls.difference_update(openings)

        tiles: dict[TilePosition, ChunkTiles] = defaultdict(dict)
        for x, y in floor:
            mask = -1
            if (x, y) in walls:
                mask = sum(1 << i for i, (dx, dy) in enumerate(_NEIGHBORS) if (x + dx, y + dy) in walls)
            tiles[x // _CHUNK, y // _CHUNK][x % _CHUNK, y % _CHUNK] = mask
        self._chunks = {key: surface for key, surface in self._chunks.items() if self._tiles[key] == tiles.get(key)}
        self._tiles = tiles
        self._layout = bounds, openings

    def _render_chunk(self, tiles: ChunkTiles) -> pygame.Surface:
        side = TILE * _CHUNK
        surface = pygame.Surface((side, side))
        surface.fill(BACKGROUND)
        for (x, y), mask in tiles.items():
            rect = pygame.Rect(x * TILE, y * TILE, TILE, TILE)
            if self._safe_atlas is not None:
                tile = "floor" if mask < 0 else f"wall_{mask}"
                surface.blit(self._safe_atlas.get(f"office_color_blind_safe_{tile}", (TILE, TILE)), rect)
                continue
            surface.fill(SURFACE, (rect.x, rect.y, TILE - 1, TILE - 1))
            if mask >= 0:
                core = rect.inflate(-TILE // 2, -TILE // 2)
                surface.fill(WALL, core)
                for i, (dx, dy) in enumerate(_NEIGHBORS):
                    if mask & (1 << i):
                        surface.fill(WALL, core.move(dx * (TILE // 4), dy * (TILE // 4)))
        return surface

    def draw(self, screen: pygame.Surface, *, safe_atlas: SpriteAtlas | None = None) -> None:
        if self._safe_atlas is not safe_atlas:
            self._chunks.clear()
            self._safe_atlas = safe_atlas
        screen.fill(BACKGROUND)
        side = TILE * _CHUNK
        area = visible_cells(screen.get_clip(), side)
        for y in range(area.top, area.bottom):
            for x in range(area.left, area.right):
                key = x, y
                if key not in self._tiles:
                    continue
                if key not in self._chunks:
                    self._chunks[key] = self._render_chunk(self._tiles[key])
                screen.blit(self._chunks[key], (x * side, y * side))
