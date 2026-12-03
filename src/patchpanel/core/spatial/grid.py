from dataclasses import dataclass
from enum import StrEnum


type Position = tuple[int, int]


class Surface(StrEnum):
    CARPET = "carpet"
    TILE = "tile"
    METAL_GRATING = "metal_grating"
    CONCRETE = "concrete"
    RAISED_FLOOR = "raised_floor"


@dataclass(frozen=True)
class Tile:
    surface: Surface
    blocks_movement: bool = False
    blocks_sight: bool = False


@dataclass(frozen=True)
class TileGrid:
    rows: tuple[tuple[Tile, ...], ...]

    def __post_init__(self) -> None:
        if not self.rows or not self.rows[0]:
            raise ValueError("A tile grid must have at least one tile")
        if any(len(row) != self.width for row in self.rows):
            raise ValueError("Tile grid rows must have the same width")

    @property
    def width(self) -> int:
        return len(self.rows[0])

    @property
    def height(self) -> int:
        return len(self.rows)

    def contains(self, x: int, y: int) -> bool:
        return 0 <= x < self.width and 0 <= y < self.height

    def tile_at(self, x: int, y: int) -> Tile:
        if not self.contains(x, y):
            raise IndexError(f"Tile outside grid: ({x}, {y})")
        return self.rows[y][x]
