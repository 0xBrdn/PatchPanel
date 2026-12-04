"""Generate palette-indexed environment tiles from the bundled palettes and autotile rules."""

from pathlib import Path

import pygame
import yaml

from facility_pixels import SPRITES as FACILITY_SPRITES
from it_pixels import SPRITES as IT_SPRITES
from office_pixels import COLORS, SPRITES as OFFICE_SPRITES

ASSETS = Path(__file__).resolve().parents[1] / "assets"


def floor_tile(zone: str, colors: dict[str, int], size: int) -> pygame.Surface:
    tile = pygame.Surface((size, size), depth=8)
    material = "server" if zone == "server_room" else zone
    tile.fill(colors[f"{material}_floor"])
    detail = colors[f"{material}_detail"]
    if zone == "office":
        for y in range(2, size, 4):
            for x in range(2 + y % 8, size - 2, 8):
                tile.fill(detail, (x, y, 3, 1))
    elif zone == "corridor":
        pygame.draw.line(tile, detail, (1, 1), (size - 2, 1))
        tile.fill(colors["shadow"], (0, size - 1, size, 1))
        tile.fill(colors["shadow"], (size - 1, 0, 1, size))
        tile.fill(detail, (4, size - 5, 6, 1))
    else:
        pygame.draw.rect(tile, detail, (1, 1, size - 2, size - 2), 1)
        for y in range(8, size - 6, 3):
            tile.fill(colors["outline"], (7, y, size - 14, 1))
        for x in (4, size - 6):
            tile.fill(colors["highlight"], (x, 4, 2, 1))
    return tile


def wall(tile: pygame.Surface, mask: int, colors: dict[str, int], bits: dict[str, int]) -> None:
    size = tile.get_width()
    def solid(x: int, y: int) -> bool:
        mid_x = size // 4 <= x < size * 3 // 4
        mid_y = size // 4 <= y < size * 3 // 4
        return bool((mid_x and mid_y)
                    or (mid_x and mask & bits["north"] and y < size // 2)
                    or (mid_x and mask & bits["south"] and y >= size // 2)
                    or (mid_y and mask & bits["west"] and x < size // 2)
                    or (mid_y and mask & bits["east"] and x >= size // 2))

    for y in range(size):
        for x in range(size):
            if solid(x, y):
                color = "wall_top"
                if not solid(x, y + 1) or not solid(x - 1, y) or not solid(x + 1, y):
                    color = "outline"
                elif not solid(x, y + 4):
                    color = "wall_face"
                elif not solid(x, y - 1):
                    color = "highlight"
                tile.set_at((x, y), colors[color])
            elif solid(x - 1, y - 2):
                tile.set_at((x, y), colors["shadow"])


def decor_sheet(root: Path, name: str, variant: str, palette: dict[str, str], sprites: dict[str, str]) -> None:
    drawings = [pixels.strip().splitlines() for pixels in sprites.values()]
    sheet = pygame.Surface((sum(len(rows[0]) for rows in drawings) * 2, 32), pygame.SRCALPHA)
    x = 0
    for rows in drawings:
        width = len(rows[0])
        sprite = pygame.Surface((width, len(rows)), pygame.SRCALPHA)
        for y, row in enumerate(rows):
            for column, symbol in enumerate(row):
                if symbol != ".":
                    sprite.set_at((column, y), palette[COLORS[symbol]])
        size = (width * 2, len(rows) * 2)
        sheet.blit(pygame.transform.scale(sprite, size), (x, 0))
        x += size[0]
    folder = root / "sprites" / "decor"
    folder.mkdir(parents=True, exist_ok=True)
    pygame.image.save(sheet, folder / f"{name}_{variant}.png")


def generate(root: Path) -> None:
    palettes = yaml.safe_load((root / "palettes/v2.yaml").read_text())
    rules = yaml.safe_load((root / "tilesets/autotile.yaml").read_text())
    size = rules["tile_size"]
    for variant in rules["variants"]:
        palette = palettes[variant]
        decor_sheet(root, "office", variant, palette, OFFICE_SPRITES)
        decor_sheet(root, "it", variant, palette, IT_SPRITES)
        decor_sheet(root, "facility", variant, palette, FACILITY_SPRITES)
        rgb = [pygame.Color(value) for value in palette.values()]
        colors = {key: i for i, key in enumerate(palette)}
        for zone in rules["zones"]:
            base = floor_tile(zone, colors, size)
            base.set_palette(rgb)
            sheet = pygame.Surface((size * 17, size), depth=8)
            sheet.set_palette(rgb)
            sheet.blit(base, (size * rules["floor_column"], 0))
            for mask, column in enumerate(rules["wall_columns_by_mask"]):
                tile = base.copy()
                wall(tile, mask, colors, rules["neighbor_bits"])
                sheet.blit(tile, (size * column, 0))
            pygame.image.save(sheet, root / "tilesets" / f"{zone}_{variant}.png")


if __name__ == "__main__":
    generate(ASSETS)
