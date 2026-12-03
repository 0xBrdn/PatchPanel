from datetime import time
from pathlib import Path

import pytest

from patchpanel.core.loader import SchemaError
from patchpanel.core.npc.schedule import load_schedule


def test_daily_schedule_resolves_boundaries_gaps_and_midnight(tmp_path: Path) -> None:
    path = tmp_path / "guard.yaml"
    path.write_text("""\
schema_version: 2
blocks:
  - {start: "06:00", end: "07:00", goal: handover}
  - {start: "22:30", end: "06:00", goal: patrol}
""", encoding="utf-8")
    schedule = load_schedule(path)
    assert schedule.goal_at(time(22, 29, 59)) is None
    assert schedule.goal_at(time(22, 30)) == "patrol"
    assert schedule.goal_at(time(0)) == "patrol"
    assert schedule.goal_at(time(5, 59, 59)) == "patrol"
    assert schedule.goal_at(time(6)) == "handover"
    assert schedule.goal_at(time(7)) is None


@pytest.mark.parametrize(("blocks", "message"), [
    ('[{start: "24:00", end: "06:00", goal: patrol}]', "HH:MM"),
    ('[{start: "06:00", end: "06:00", goal: patrol}]', "identical endpoints"),
    ('[{start: "01:00", end: "06:00", goal: " "}]', "goal"),
    ('[{start: "22:00", end: "05:00", goal: patrol}, {start: "04:59", end: "06:00", goal: break}]',
     "Overlapping"),
    ('[{start: "08:00", end: "09:00"}]', "goal"),
])
def test_invalid_schedule_reports_file_and_problem(tmp_path: Path, blocks: str, message: str) -> None:
    path = tmp_path / "invalid.yaml"
    path.write_text(f"blocks: {blocks}\n", encoding="utf-8")
    with pytest.raises(SchemaError, match=message) as error:
        load_schedule(path)
    assert str(path) in str(error.value)
