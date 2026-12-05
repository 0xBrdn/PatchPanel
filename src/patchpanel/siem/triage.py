from dataclasses import dataclass

from patchpanel.core.events import Event, EventBus
from patchpanel.siem.correlation import Incident, Severity


@dataclass(frozen=True)
class IncidentSeverityChanged(Event):
    entity: str
    started_at: float
    previous: Severity | None
    severity: Severity


@dataclass(frozen=True)
class IncidentResolved(Event):
    entity: str
    started_at: float


class IncidentTriage:
    def __init__(self, events: EventBus) -> None:
        self._events = events
        self._severities: dict[tuple[str, float], Severity] = {}
        self._false_positives: set[tuple[str, float]] = set()

    @property
    def false_positives(self) -> int:
        return len(self._false_positives)

    def observe(self, incident: Incident) -> None:
        key = incident.entity, incident.timeline[0].trigger.timestamp
        previous = self._severities.get(key)
        if previous != incident.severity:
            self._severities[key] = incident.severity
            self._events.publish(IncidentSeverityChanged(*key, previous, incident.severity))

    def close(self, incident: Incident) -> None:
        self.observe(incident)
        self._events.publish(IncidentResolved(incident.entity, incident.timeline[0].trigger.timestamp))

    def classify(self, incident: Incident, *, false_positive: bool) -> None:
        self.observe(incident)
        key = incident.entity, incident.timeline[0].trigger.timestamp
        if false_positive:
            self._false_positives.add(key)
        else:
            self._false_positives.discard(key)
