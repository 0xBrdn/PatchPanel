from pathlib import Path

import pytest

from patchpanel.core.loader import SchemaError
from patchpanel.siem.rules import RuleEngine
from patchpanel.siem.store import EventStore, Record


def test_rules_replay_event_time_with_independent_suppression(tmp_path: Path) -> None:
    path = tmp_path / "rules.yaml"
    path.write_text("""rules:
  - id: repeated
    query: kind == "test"
    threshold: 2
    window_seconds: 4
    suppression_seconds: 3
  - id: immediate
    query: host == "special"
    threshold: 1
    window_seconds: 1
""", encoding="utf-8")
    engine = RuleEngine.from_yaml(path)
    store = EventStore()
    for timestamp in (7, 0, 4, 5, 6, 8):
        store.add(Record(timestamp, "syslog", "special" if timestamp == 6 else "desk", "test", {}))
    expected = [("repeated", 5, 2), ("immediate", 6, 1), ("repeated", 8, 4)]
    for _ in range(2):
        assert [(d.rule_id, d.trigger.timestamp, d.count) for d in engine.evaluate(store)] == expected


@pytest.mark.parametrize("override", [
    "threshold: 0", "suppression_seconds: -1", "window_seconds: .inf", "query: unknown()", "unknown: true",
])
def test_invalid_rules_fail_at_load_time(tmp_path: Path, override: str) -> None:
    path = tmp_path / "rules.yaml"
    fields = {"id": "test", "query": "source == 'ad'", "threshold": "1", "window_seconds": "10"}
    key, value = override.split(": ", 1)
    fields[key] = value
    path.write_text("rules:\n  - " + "\n    ".join(f"{key}: {value}" for key, value in fields.items()), encoding="utf-8")
    with pytest.raises(SchemaError):
        RuleEngine.from_yaml(path)
