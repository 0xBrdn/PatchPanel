from collections.abc import Mapping, Set
from dataclasses import dataclass, field
from random import Random

from patchpanel.core.events import EventBus
from patchpanel.core.npc import NPC, BehaviorState, Role
from patchpanel.core.npc.goals import GoalExecutor, GoalStatus
from patchpanel.core.spatial.grid import Position, TileGrid
from patchpanel.core.world import Door


@dataclass(frozen=True)
class Waypoint:
    position: Position
    dwell_ticks: int = 0
    alternatives: tuple[Position, ...] = ()

    def __post_init__(self) -> None:
        if type(self.dwell_ticks) is not int or self.dwell_ticks < 0:
            raise ValueError("Waypoint dwell must be a nonnegative number of ticks")


class Patrol:
    def __init__(self, guard: NPC, route: tuple[Waypoint, ...], rng: Random) -> None:
        if guard.role != Role.SECURITY_GUARD or not route:
            raise ValueError("A patrol requires a security guard and at least one waypoint")
        self.guard = guard
        self.route = route
        self._rng = rng
        self._index = 0
        self._dwell = 0
        self._goal: GoalExecutor | None = None

    def advance(
        self, grid: TileGrid, events: EventBus, *, doors: Mapping[Position, Door] | None = None,
        occupied: Set[Position] = frozenset(),
    ) -> GoalStatus:
        """Advance one simulation tick, choosing a destination once per waypoint visit."""
        if self.guard.state not in (BehaviorState.IDLE, BehaviorState.WALKING, BehaviorState.PATROLLING):
            return GoalStatus.WAITING
        self.guard.transition_to(BehaviorState.PATROLLING)
        if self._dwell:
            self._dwell -= 1
            return GoalStatus.WAITING
        waypoint = self.route[self._index]
        if self._goal is None:
            target = waypoint.position
            if waypoint.alternatives:
                target = self._rng.choice((target, *waypoint.alternatives))
            self._goal = GoalExecutor(self.guard, target)
        status = self._goal.advance(grid, events, doors=doors, occupied=occupied)
        if status is GoalStatus.ARRIVED:
            self._dwell = waypoint.dwell_ticks
            self._index = (self._index + 1) % len(self.route)
            self._goal = None
        return status


@dataclass
class PointOfInterest:
    """One reservable tile per place at a shared break location."""

    id: str
    places: tuple[Position, ...]
    _reservations: dict[str, Position] = field(default_factory=dict, init=False, repr=False)

    def __post_init__(self) -> None:
        if not self.places or len(set(self.places)) != len(self.places):
            raise ValueError("A point of interest requires distinct places")

    def reserve(self, npc_id: str, occupied: Set[Position]) -> Position | None:
        if npc_id in self._reservations:
            return self._reservations[npc_id]
        for place in self.places:
            if place not in occupied and place not in self._reservations.values():
                self._reservations[npc_id] = place
                return place
        return None

    def release(self, npc_id: str) -> None:
        self._reservations.pop(npc_id, None)


class BreakRoutine:
    def __init__(self, npc: NPC, location: PointOfInterest, duration_ticks: int) -> None:
        if type(duration_ticks) is not int or duration_ticks < 1:
            raise ValueError("Break duration must be a positive number of ticks")
        self.npc = npc
        self.location = location
        self._remaining = duration_ticks
        self._goal: GoalExecutor | None = None

    def finish(self) -> None:
        if self._remaining == 0:
            return
        if self._goal is not None:
            self.location.release(self.npc.id)
        self._remaining = 0
        self._goal = None
        if self.npc.state in (BehaviorState.ON_BREAK, BehaviorState.WALKING):
            self.npc.transition_to(BehaviorState.IDLE)

    def advance(
        self, grid: TileGrid, events: EventBus, *, doors: Mapping[Position, Door] | None = None,
        occupied: Set[Position] = frozenset(),
    ) -> GoalStatus:
        if self._remaining == 0:
            return GoalStatus.ARRIVED
        if self.npc.state in (BehaviorState.CHASING, BehaviorState.INVESTIGATING):
            self.finish()
            return GoalStatus.BLOCKED
        if self._goal is None:
            place = self.location.reserve(self.npc.id, occupied - {self.npc.position})
            if place is None:
                return GoalStatus.WAITING
            self._goal = GoalExecutor(self.npc, place)
            self.npc.transition_to(BehaviorState.WALKING)
        status = self._goal.advance(grid, events, doors=doors, occupied=occupied)
        if status is GoalStatus.BLOCKED:
            self.location.release(self.npc.id)
            self._goal = None
        if status is not GoalStatus.ARRIVED:
            return status
        if self.npc.state is not BehaviorState.ON_BREAK:
            self.npc.transition_to(BehaviorState.ON_BREAK)
        else:
            if self._remaining == 1:
                self.finish()
                return GoalStatus.ARRIVED
            self._remaining -= 1
        return GoalStatus.WAITING
