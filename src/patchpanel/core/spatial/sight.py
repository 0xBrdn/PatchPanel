from collections.abc import Set

from patchpanel.core.spatial.grid import Position, TileGrid, ray_tiles


def has_line_of_sight(
    grid: TileGrid,
    origin: Position,
    target: Position,
    *,
    closed_doors: Set[Position] = frozenset(),
    opaque_furniture: Set[Position] = frozenset(),
) -> bool:
    """Trace between tile centers. Any opaque tile touched, including at a corner, blocks sight."""
    if not grid.contains(*origin) or not grid.contains(*target):
        return False

    def opaque(position: Position) -> bool:
        return position in closed_doors or position in opaque_furniture or grid.tile_at(*position).blocks_sight

    return not any(opaque(tile) for tile in ray_tiles(origin, target))
