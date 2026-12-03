from collections.abc import Set

from patchpanel.core.spatial.grid import Position, TileGrid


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

    x, y = origin
    dx, dy = abs(target[0] - x), abs(target[1] - y)
    step_x = 1 if target[0] > x else -1
    step_y = 1 if target[1] > y else -1
    # Compare distances to the next vertical and horizontal boundaries in integer units.
    error = dy - dx
    while not opaque((x, y)):
        if (x, y) == target:
            return True
        if error == 0 and (opaque((x + step_x, y)) or opaque((x, y + step_y))):
            return False
        cross_x = error <= 0
        cross_y = error >= 0
        if cross_x:
            x += step_x
            error += 2 * dy
        if cross_y:
            y += step_y
            error -= 2 * dx
    return False
