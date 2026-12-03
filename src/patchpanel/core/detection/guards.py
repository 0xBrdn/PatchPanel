from collections import deque
from collections.abc import Mapping, Set
from dataclasses import dataclass

from patchpanel.core.actor import Actor
from patchpanel.core.detection.incidents import GuardAction, GuardActivity
from patchpanel.core.events import AlertRaised, EventBus
from patchpanel.core.npc import NPC, BehaviorState, Clothing, Role
from patchpanel.core.npc.goals import GoalExecutor, GoalStatus
from patchpanel.core.security.desk import SecurityDesk
from patchpanel.core.spatial.grid import Position, TileGrid
from patchpanel.core.world import Door


@dataclass(frozen=True)
class IDChallenge:
    required_clothing: Clothing
    expected_pretext: str

    def accepts(self, disguise: Clothing, pretext: str) -> bool:
        required = self.required_clothing
        return (
            pretext == self.expected_pretext
            and (not required.it_vest or disguise.it_vest)
            and (not required.visitor_badge or disguise.visitor_badge)
            and (not required.uniform or disguise.uniform)
        )


class GuardResponse:
    def __init__(self, guard: NPC, events: EventBus, *, desk: SecurityDesk | None = None) -> None:
        if guard.role != Role.SECURITY_GUARD:
            raise ValueError("Guard response requires a security guard")
        self.guard = guard
        self._events = events
        self._desk = desk
        self._pending: AlertRaised | None = None
        self._goal: GoalExecutor | None = None
        self._search: deque[Position] = deque()
        self._subject_id: str | None = None
        self._report: AlertRaised | None = None
        events.subscribe(AlertRaised, self._on_alert)

    def _on_alert(self, alert: AlertRaised) -> None:
        if alert.room_id != self.guard.room_id or self.guard.state == BehaviorState.CHASING:
            return
        if self._desk is None:
            self.investigate(alert.position, report=alert)
            return
        if self._pending is not None:
            return
        self._pending = alert

        def respond() -> None:
            if self._pending is alert:
                self._pending = None
                if self.guard.room_id == alert.room_id and self.guard.state != BehaviorState.CHASING:
                    self.investigate(alert.position, report=alert)

        self._desk.dispatch(respond)

    def _log(self, action: GuardAction, position: Position, subject_id: str | None = None) -> None:
        self._events.publish(GuardActivity(action, self.guard.id, self.guard.room_id, position, subject_id, self._report))

    def investigate(self, position: Position, *, report: AlertRaised | None = None) -> None:
        self._pending = None
        self._report = report
        self.guard.transition_to(BehaviorState.INVESTIGATING)
        self._subject_id = None
        self._goal = GoalExecutor(self.guard, position)
        x, y = position
        self._search = deque(((x, y - 1), (x + 1, y), (x, y + 1), (x - 1, y)))

        self._log(GuardAction.INVESTIGATING, position)

    def _within_reach(self, subject: Actor) -> bool:
        x, y = self.guard.position
        return (self.guard.room_id == subject.room_id and not self.guard.in_transit and not subject.in_transit
                and abs(x - subject.position[0]) + abs(y - subject.position[1]) <= 1)

    def challenge(self, subject: Actor, check: IDChallenge, disguise: Clothing, pretext: str) -> bool:
        if self.guard.state != BehaviorState.INVESTIGATING or not self._within_reach(subject):
            raise ValueError("An ID challenge requires an investigating guard within reach of the subject")
        self._pending = None
        self._search.clear()
        if check.accepts(disguise, pretext):
            self._goal = None
            self.guard.transition_to(BehaviorState.IDLE)
            self._log(GuardAction.CLEARED, subject.position, subject.id)
            return True
        self._subject_id = subject.id
        self._goal = GoalExecutor(self.guard, subject.position)
        self.guard.transition_to(BehaviorState.CHASING)
        self._log(GuardAction.PURSUING, subject.position, subject.id)
        return False

    def advance(
        self, grid: TileGrid, *, visible_subject: Actor | None = None,
        doors: Mapping[Position, Door] | None = None, occupied: Set[Position] = frozenset(),
    ) -> GoalStatus:
        """Advance one tick on the guard's floor using only the supplied sighting."""
        if self._goal is None:
            return GoalStatus.ARRIVED
        if self.guard.state == BehaviorState.CHASING:
            if visible_subject is None or visible_subject.id != self._subject_id:
                self.investigate(self._goal.destination, report=self._report)
            else:
                if self._within_reach(visible_subject):
                    self._goal.destination = visible_subject.position
                    return GoalStatus.ARRIVED
                if self._goal.destination != visible_subject.position:
                    self._goal = GoalExecutor(self.guard, visible_subject.position)
                # The target occupies the last tile. Stop adjacent on the next tick.
                return self._goal.advance(grid, self._events, doors=doors, occupied=occupied - {visible_subject.position})
        result = self._goal.advance(grid, self._events, doors=doors, occupied=occupied)
        if result in (GoalStatus.ARRIVED, GoalStatus.BLOCKED):
            while self._search:
                tile = self._search.popleft()
                if grid.contains(*tile) and not grid.tile_at(*tile).blocks_movement:
                    self._goal = GoalExecutor(self.guard, tile)
                    return GoalStatus.MOVING
            self._goal = None
            self.guard.transition_to(BehaviorState.IDLE)
            self._log(GuardAction.SEARCH_ENDED, self.guard.position)
        return result
