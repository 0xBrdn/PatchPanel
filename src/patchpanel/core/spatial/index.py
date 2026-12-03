from collections.abc import Set
from math import floor, hypot, isfinite

from patchpanel.core.spatial.grid import Position, TileGrid
from patchpanel.core.spatial.lighting import RoomLighting
from patchpanel.core.spatial.vision import VisionCone


class SpatialIndex:
    """Index actor and object IDs on one floor by their current tile."""

    def __init__(self, cell_size: int = 8) -> None:
        if type(cell_size) is not int or cell_size < 1:
            raise ValueError("Cell size must be a positive whole number of tiles")
        self._cell_size = cell_size
        self._positions: dict[str, Position] = {}
        self._cells: dict[Position, set[str]] = {}

    def _cell(self, position: Position) -> Position:
        return position[0] // self._cell_size, position[1] // self._cell_size

    def update(self, entity_id: str, position: Position) -> None:
        """Insert an entity or move it to its latest position."""
        cell = self._cell(position)
        previous = self._positions.get(entity_id)
        if previous is not None and self._cell(previous) != cell:
            self.remove(entity_id)
        self._positions[entity_id] = position
        self._cells.setdefault(cell, set()).add(entity_id)

    def remove(self, entity_id: str) -> None:
        cell = self._cell(self._positions.pop(entity_id))
        self._cells[cell].remove(entity_id)
        if not self._cells[cell]:
            del self._cells[cell]

    def nearby(self, origin: Position, radius: float) -> tuple[str, ...]:
        """Return IDs within the inclusive Euclidean radius, sorted for deterministic replay."""
        if not isfinite(radius) or radius < 0:
            raise ValueError("Radius must be finite and nonnegative")
        x, y = origin
        extent = floor(radius)
        left, top = self._cell((x - extent, y - extent))
        right, bottom = self._cell((x + extent, y + extent))
        if (right - left + 1) * (bottom - top + 1) <= len(self._cells):
            cells = ((cx, cy) for cx in range(left, right + 1) for cy in range(top, bottom + 1))
        else:
            cells = ((cx, cy) for cx, cy in self._cells if left <= cx <= right and top <= cy <= bottom)
        matches = []
        for cell in cells:
            for entity_id in self._cells.get(cell, ()):
                px, py = self._positions[entity_id]
                if hypot(px - x, py - y) <= radius:
                    matches.append(entity_id)
        return tuple(sorted(matches))

    def in_cone(
        self, grid: TileGrid, cone: VisionCone, *, lighting: RoomLighting = RoomLighting(),
        closed_doors: Set[Position] = frozenset(), opaque_furniture: Set[Position] = frozenset(),
    ) -> tuple[str, ...]:
        return tuple(
            entity_id for entity_id in self.nearby(cone.origin, cone.range_tiles)
            if cone.can_see(grid, self._positions[entity_id], lighting=lighting,
                            closed_doors=closed_doors, opaque_furniture=opaque_furniture)
        )
