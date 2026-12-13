from collections.abc import Sequence
from enum import StrEnum
from typing import Literal

from patchpanel.ad.domain import Domain
from patchpanel.ad.events import EventId
from patchpanel.core.detection.level import DetectionMeter, DetectionTier
from patchpanel.core.detection.tool_noise import ToolObserved
from patchpanel.core.events import AlertRaised, CameraDetected
from patchpanel.core.mission import (
    CredentialObtained,
    DomainAdminReached,
    MissionObjective,
    MissionState,
    NoCameraSightings,
    StealthCap,
    evaluate_objectives,
)
from patchpanel.core.operations import Operation, OperationRules
from patchpanel.network.firewall import Firewall
from patchpanel.siem.edr import EndpointEvent
from patchpanel.siem.triage import IncidentResolved, IncidentTriage


class Outcome(StrEnum):
    RUNNING = "Running"
    WON = "Won"
    TIMED_OUT = "Time expired"
    DETECTED = "Detected"
    OUTAGE = "Service outage"
    EXPOSED = "Suspicion limit reached"


class MissionMonitor:
    def __init__(
        self, objectives: Sequence[MissionObjective], state: MissionState, *,
        duration_ms: int, role: Literal["Blue", "Red"], detection_limit: int = 100,
        operation: OperationRules | None = None,
    ) -> None:
        if type(duration_ms) is not int or duration_ms <= 0:
            raise ValueError("Mission duration must be a positive number of milliseconds")
        if role not in ("Blue", "Red"):
            raise ValueError("Unknown mission role")
        self.objectives = tuple(objectives)
        if not self.objectives or len({obj.id for obj in self.objectives}) != len(self.objectives):
            raise ValueError("Mission objectives must be nonempty and have unique IDs")
        self.state = state
        self.role = role
        self.remaining_ms = duration_ms
        events = state.world.cabling.events
        self.triage = IncidentTriage(events)
        self.alert_fatigue = 0
        self.detection = DetectionMeter(detection_limit, events)
        self.outcome = Outcome.RUNNING
        self._seen: dict[Domain | Firewall, int] = {}
        if role == "Red":
            self._seen.update((domain, len(domain.security_events)) for domain in state.domains.values())
            self._seen.update((fw, len(fw.alerts)) for fw in state.firewalls.values())
        events.subscribe(AlertRaised, self._on_alert)
        events.subscribe(ToolObserved, self._on_tool)
        self._start_tick = state.world.clock.tick
        self._achieved: set[str] = set()
        events.subscribe(CameraDetected, self._camera)
        events.subscribe(IncidentResolved, self._resolved)
        events.subscribe(EndpointEvent, self._endpoint)
        self.operation = Operation(self, operation, duration_ms) if operation else None
        self.advance(0)

    def _camera(self, event: CameraDetected) -> None:
        self.state.camera_sightings.add((event.actor_id, event.camera_id))

    def _resolved(self, event: IncidentResolved) -> None:
        self.state.closed_incidents.add(event.entity)

    def _endpoint(self, event: EndpointEvent) -> None:
        if event.action == "host_isolated":
            clock = self.state.world.clock
            elapsed = round((clock.tick - self._start_tick) * clock.tick_seconds * 1000)
            self.state.containment_ms.setdefault(event.host, elapsed)


    @property
    def noise(self) -> int:
        return self.detection.noise

    @property
    def detection_limit(self) -> int:
        return self.detection.limit

    def _on_tool(self, event: ToolObserved) -> None:
        if self.outcome == Outcome.RUNNING:
            profile = event.profile
            self.detection.add_noise(profile.network + profile.log_artifacts + profile.edr)

    def _on_alert(self, alert: AlertRaised) -> None:
        if self.outcome == Outcome.RUNNING:
            self.detection.add_noise(1)

    def advance(self, elapsed_ms: int) -> Outcome:
        if type(elapsed_ms) is not int or elapsed_ms < 0:
            raise ValueError("Elapsed time must be a nonnegative number of milliseconds")
        if self.outcome != Outcome.RUNNING:
            return self.outcome
        if self.operation:
            self.operation.advance(min(self.remaining_ms, elapsed_ms))
        self.remaining_ms = max(0, self.remaining_ms - elapsed_ms)
        if self.role == "Red":
            new_noise = 0
            for domain in self.state.domains.values():
                events = domain.security_events
                new_noise += sum(event.event_id in (EventId.FAILED_LOGON, EventId.PRIVILEGED_GROUP_MEMBER_ADDED)
                                  for event in events[self._seen.get(domain, 0):])
                self._seen[domain] = len(events)
            for firewall in self.state.firewalls.values():
                count = len(firewall.alerts)
                new_noise += max(0, count - self._seen.get(firewall, 0))
                self._seen[firewall] = count
            self.detection.add_noise(new_noise)
        self.state.detection_level = self.detection.level
        self.results = evaluate_objectives(self.objectives, self.state)
        for objective in self.objectives:
            if isinstance(objective, (CredentialObtained, DomainAdminReached)):
                if self.results[objective.id]:
                    self._achieved.add(objective.id)
                self.results[objective.id] = objective.id in self._achieved
        guards_only = all(isinstance(obj, (StealthCap, NoCameraSightings)) for obj in self.objectives)
        if self.role == "Red" and self.detection.tier == DetectionTier.LOCKDOWN:
            self.outcome = Outcome.DETECTED
        elif self.operation and self.operation.limit_reached:
            self.outcome = Outcome.OUTAGE if self.role == "Blue" else Outcome.EXPOSED
        elif guards_only and self.remaining_ms == 0 and all(self.results.values()):
            self.outcome = Outcome.WON
        elif self.remaining_ms == 0:
            self.outcome = Outcome.TIMED_OUT
        elif not guards_only and all(self.results.values()):
            self.outcome = Outcome.WON
        if self.role == "Blue":
            self.alert_fatigue = self.operation.errors if self.operation else self.triage.false_positives
        return self.outcome
