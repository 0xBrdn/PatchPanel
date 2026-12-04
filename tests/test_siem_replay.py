from pathlib import Path

import pytest

from patchpanel.core.clock import SimClock
from patchpanel.core.events import EventBus
from patchpanel.core.loader import SchemaError
from patchpanel.siem.collectors import Collectors
from patchpanel.siem.replay import TelemetryReplay
from patchpanel.siem.store import EventStore


def test_exercise_reports_reach_the_siem_on_relative_ticks() -> None:
    clock = SimClock(1)
    events = EventBus()
    store = EventStore()
    Collectors(store, lambda: clock.sim_time, events=events)
    clock.advance()
    TelemetryReplay.ransomware_exercise().start(clock, events)
    assert not store.query()
    for _ in range(8):
        clock.advance()
    records = store.query('source == "edr" and exercise == True')
    assert [(r.timestamp, r.host, r.kind) for r in records] == [
        (2, "files-east", "share_impact_reported"), (5, "files-east", "share_impact_reported"),
        (8, "files-west", "additional_host_reported"), (9, "files-west", "share_impact_reported"),
    ]


def test_invalid_observation_is_rejected_at_load_time(tmp_path: Path) -> None:
    path = tmp_path / "exercise.yaml"
    path.write_text("observations: [{tick: 0, host: desk, kind: share_impact_reported, subject: test}]", encoding="utf-8")
    with pytest.raises(SchemaError):
        TelemetryReplay.from_yaml(path)
