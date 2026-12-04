from collections.abc import Callable, Iterable
from dataclasses import dataclass
from enum import StrEnum
from math import isfinite

from patchpanel.siem.rules import Detection
from patchpanel.siem.store import Record


_DOMAINS = {
    "badge": "physical", "camera": "physical", "syslog": "network",
    "firewall": "network", "ad": "identity", "edr": "endpoint",
}

_TACTICS = {
    "badge-denied": "initial-access",
    "badge-credential-mismatch": "initial-access",
    "port-security-violation": "initial-access",
    "dhcp-snooping-drop": "credential-access",
    "arp-inspection-drop": "credential-access",
    "failed-logon-burst": "credential-access",
    "rc4-service-ticket-burst": "credential-access",
    "tgt-without-required-preauth": "credential-access",
    "privileged-ntlm-logon": "lateral-movement",
    "usb-insertion": "initial-access",
    "camera-offline": "defense-evasion",
}


class Severity(StrEnum):
    MEDIUM = "medium"
    HIGH = "high"


@dataclass(frozen=True)
class Incident:
    entity: str
    severity: Severity
    timeline: tuple[Detection, ...]
    tags: frozenset[str]


def _entity(record: Record) -> str:
    location = record.fields.get("room_id") or record.fields.get("from_room")
    return location if isinstance(location, str) else record.host


def correlate(
    detections: Iterable[Detection], *, max_gap_seconds: float = 60,
    entity_for: Callable[[Record], str] = _entity,
) -> list[Incident]:
    """Join detections for one entity across domains until the allowed inactivity gap expires."""
    if not isfinite(max_gap_seconds) or max_gap_seconds < 0:
        raise ValueError("Maximum correlation gap must be finite and nonnegative")
    sessions: list[tuple[str, list[Detection]]] = []
    active: dict[str, list[Detection]] = {}
    for detection in sorted(detections, key=lambda d: d.trigger.timestamp):
        record = detection.trigger
        entity = entity_for(record)
        if not entity or record.source not in _DOMAINS:
            continue
        timeline = active.get(entity)
        if timeline is None or record.timestamp - timeline[-1].trigger.timestamp > max_gap_seconds:
            timeline = []
            active[entity] = timeline
            sessions.append((entity, timeline))
        timeline.append(detection)

    incidents = []
    for entity, timeline in sessions:
        domains = {_DOMAINS[d.trigger.source] for d in timeline}
        if len(domains) >= 2:
            severity = Severity.HIGH if len(domains) >= 3 else Severity.MEDIUM
            tags = frozenset(_TACTICS[d.rule_id] for d in timeline if d.rule_id in _TACTICS)
            incidents.append(Incident(entity, severity, tuple(timeline), tags))
    return incidents
