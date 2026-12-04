from dataclasses import replace
from typing import Literal

import pytest

from patchpanel.ad.domain import Domain
from patchpanel.ad.events import EventId
from patchpanel.core.mission import DirectoryEvent, MissionState
from patchpanel.core.mission_monitor import MissionMonitor
from patchpanel.core.mission_score import score_mission
from patchpanel.core.topology import World
from patchpanel.siem.correlation import Incident, Severity
from patchpanel.siem.rules import Detection
from patchpanel.siem.store import Record
from patchpanel.siem.triage import IncidentSeverityChanged


@pytest.mark.parametrize("role, expected", [("Blue", 99), ("Red", 100)])
def test_triage_counts_distinct_false_positives_at_mission_end(role: Literal["Blue", "Red"], expected: int) -> None:
    domain = Domain("lab")
    world = World([])
    monitor = MissionMonitor([DirectoryEvent("login", "lab", EventId.LOGON, "alice")],
                             MissionState(world, domains={"lab": domain}), role=role, duration_ms=10)
    changes: list[IncidentSeverityChanged] = []
    world.cabling.events.subscribe(IncidentSeverityChanged, changes.append)
    alert = Detection("badge-denied", Record(1, "badge", "desk", "scan", {}), 1)
    incident = Incident("desk", Severity.MEDIUM, (alert,), frozenset())
    monitor.triage.observe(incident)
    elevated = replace(incident, severity=Severity.HIGH)
    for verdict in (True, True, False, True):
        monitor.triage.classify(elevated, false_positive=verdict)
        assert monitor.triage.false_positives == int(verdict)
    assert [(e.previous, e.severity) for e in changes] == [(None, Severity.MEDIUM), (Severity.MEDIUM, Severity.HIGH)]
    domain.record_logon("alice", "Kerberos")
    monitor.advance(1)
    monitor.triage.classify(elevated, false_positive=False)
    score = score_mission(monitor)
    assert score.percent == 100
    assert score.team_percent == expected
