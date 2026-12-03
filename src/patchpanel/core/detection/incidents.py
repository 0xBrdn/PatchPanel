from dataclasses import dataclass
from enum import StrEnum

from patchpanel.core.clock import SimClock
from patchpanel.core.events import AlertRaised, CameraHeartbeatLost, Event, EventBus
from patchpanel.core.spatial.grid import Position


class GuardAction(StrEnum):
    INVESTIGATING = "Investigating"
    CLEARED = "ID check passed"
    PURSUING = "ID check failed, pursuit started"
    SEARCH_ENDED = "Search ended"


@dataclass(frozen=True)
class GuardActivity(Event):
    action: GuardAction
    guard_id: str
    room_id: str
    position: Position
    subject_id: str | None
    report: AlertRaised | None


@dataclass(frozen=True)
class PhysicalIncident(Event):
    tick: int
    activity: AlertRaised | GuardActivity | CameraHeartbeatLost


class PhysicalIncidentFeed:
    def __init__(self, clock: SimClock, events: EventBus) -> None:
        self.entries: list[PhysicalIncident] = []
        self._clock = clock
        self._events = events
        events.subscribe(AlertRaised, self._record)
        events.subscribe(GuardActivity, self._record)
        events.subscribe(CameraHeartbeatLost, self._record)

    def _record(self, activity: AlertRaised | GuardActivity | CameraHeartbeatLost) -> None:
        entry = PhysicalIncident(self._clock.tick, activity)
        self.entries.append(entry)
        self._events.publish(entry)
