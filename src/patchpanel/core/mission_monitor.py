from collections.abc import Sequence
from enum import StrEnum
from typing import Literal

from patchpanel.ad.domain import Domain
from patchpanel.ad.events import EventId
from patchpanel.core.mission import MissionObjective, MissionState, evaluate_objectives
from patchpanel.network.firewall import Firewall


class Outcome(StrEnum):
    RUNNING = "Running"
    WON = "Won"
    TIMED_OUT = "Time expired"
    DETECTED = "Detected"


class MissionMonitor:
    def __init__(
        self, objectives: Sequence[MissionObjective], state: MissionState, *,
        duration_ms: int, role: Literal["Blue", "Red"], detection_limit: int = 100,
    ):
        if type(duration_ms) is not int or duration_ms <= 0:
            raise ValueError("Mission duration must be a positive number of milliseconds")
        if type(detection_limit) is not int or detection_limit <= 0:
            raise ValueError("Detection limit must be a positive integer")
        if role not in ("Blue", "Red"):
            raise ValueError("Unknown mission role")
        self.objectives = tuple(objectives)
        if not self.objectives or len({obj.id for obj in self.objectives}) != len(self.objectives):
            raise ValueError("Mission objectives must be nonempty and have unique IDs")
        self.state = state
        self.role = role
        self.remaining_ms = duration_ms
        self.detection_limit = detection_limit
        self.noise = 0
        self.outcome = Outcome.RUNNING
        self._seen: dict[Domain | Firewall, int] = {}
        if role == "Red":
            self._seen.update((domain, len(domain.security_events)) for domain in state.domains.values())
            self._seen.update((fw, len(fw.alerts)) for fw in state.firewalls.values())
        self.advance(0)

    def advance(self, elapsed_ms: int) -> Outcome:
        if type(elapsed_ms) is not int or elapsed_ms < 0:
            raise ValueError("Elapsed time must be a nonnegative number of milliseconds")
        if self.outcome != Outcome.RUNNING:
            return self.outcome
        self.remaining_ms = max(0, self.remaining_ms - elapsed_ms)
        if self.role == "Red":
            for domain in self.state.domains.values():
                events = domain.security_events
                self.noise += sum(event.event_id in (EventId.FAILED_LOGON, EventId.PRIVILEGED_GROUP_MEMBER_ADDED)
                                  for event in events[self._seen.get(domain, 0):])
                self._seen[domain] = len(events)
            for firewall in self.state.firewalls.values():
                count = len(firewall.alerts)
                self.noise += count - self._seen.get(firewall, 0)
                self._seen[firewall] = count
            self.noise = min(self.noise, self.detection_limit)
        self.results = evaluate_objectives(self.objectives, self.state)
        if self.noise == self.detection_limit:
            self.outcome = Outcome.DETECTED
        elif self.remaining_ms == 0:
            self.outcome = Outcome.TIMED_OUT
        elif all(self.results.values()):
            self.outcome = Outcome.WON
        return self.outcome
