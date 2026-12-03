from collections.abc import Mapping, Set
from heapq import heappop, heappush

from patchpanel.core.spatial.grid import Position, TileGrid
from patchpanel.core.world import Door


def find_path(
    grid: TileGrid,
    start: Position,
    goal: Position,
    *,
    doors: Mapping[Position, Door] | None = None,
    badge_level: int | None = None,
    blocked: Set[Position] = frozenset(),
) -> tuple[Position, ...]:
    """Return a shortest cardinal path including both endpoints, or an empty tuple."""
    def walkable(position: Position) -> bool:
        if position in blocked or not grid.contains(*position) or grid.tile_at(*position).blocks_movement:
            return False
        door = doors.get(position) if doors is not None else None
        return door is None or door.allows_access(badge_level)

    def remaining(position: Position) -> int:
        return abs(position[0] - goal[0]) + abs(position[1] - goal[1])

    if not walkable(start) or not walkable(goal):
        return ()

    frontier = [(remaining(start), 0, start)]
    distance = {start: 0}
    parent: dict[Position, Position] = {}
    while frontier:
        _, steps, current = heappop(frontier)
        if steps != distance[current]:
            continue
        if current == goal:
            path = [current]
            while current != start:
                current = parent[current]
                path.append(current)
            return tuple(reversed(path))

        x, y = current
        next_steps = steps + 1
        for neighbor in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if neighbor in distance and distance[neighbor] <= next_steps:
                continue
            if walkable(neighbor):
                distance[neighbor] = next_steps
                parent[neighbor] = current
                heappush(frontier, (next_steps + remaining(neighbor), next_steps, neighbor))
    return ()
