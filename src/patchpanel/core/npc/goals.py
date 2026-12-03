from collections.abc import Mapping, Set
from dataclasses import dataclass, field
from enum import StrEnum

from patchpanel.core.events import EventBus
from patchpanel.core.npc import NPC, BehaviorState
from patchpanel.core.spatial.grid import Position, TileGrid
from patchpanel.core.spatial.pathfinding import find_path
from patchpanel.core.world import Door


class GoalStatus(StrEnum):
    MOVING = "moving"
    WAITING = "waiting"
    BLOCKED = "blocked"
    ARRIVED = "arrived"


@dataclass
class GoalExecutor:
    npc: NPC
    destination: Position
    _detouring: bool = field(default=False, init=False)

    def advance(
        self, grid: TileGrid, events: EventBus, *, doors: Mapping[Position, Door] | None = None,
        occupied: Set[Position] = frozenset(),
    ) -> GoalStatus:
        """Advance one tile. After yielding once, route around occupied tiles until arrival."""
        npc = self.npc
        if npc.in_transit:
            return GoalStatus.WAITING
        if not grid.contains(*self.destination) or grid.tile_at(*self.destination).blocks_movement:
            return GoalStatus.BLOCKED
        if npc.position != self.destination:
            obstacles = occupied - {npc.position} if self._detouring else frozenset()
            path = find_path(grid, npc.position, self.destination, doors=doors,
                             badge_level=npc.badge_level, blocked=obstacles)
            if not path:
                return GoalStatus.BLOCKED
            step = path[1]
            if step in occupied:
                self._detouring = True
                return GoalStatus.WAITING
            door = doors.get(step) if doors else None
            if door is not None:
                moved = npc.move_through(door, step, events)
            else:
                moved = npc.step(step, grid, events)
            if not moved:
                return GoalStatus.BLOCKED
            if npc.position != self.destination:
                if npc.state in (BehaviorState.IDLE, BehaviorState.WORKING, BehaviorState.ON_BREAK):
                    npc.transition_to(BehaviorState.WALKING)
                return GoalStatus.MOVING
        self._detouring = False
        if npc.state is BehaviorState.WALKING:
            npc.transition_to(BehaviorState.IDLE)
        return GoalStatus.ARRIVED
