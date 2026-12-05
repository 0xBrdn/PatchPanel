from pathlib import Path

import pytest

from patchpanel.core.gadgets.jammer import Jammer
from patchpanel.core.scenario import load_scenario, main
from patchpanel.siem.edr import EndpointEvent

BASE = """schema_version: 2
duration_ms: 1000
objectives: [{type: link_state, id: uplink, device: desk-pc, port: eth0, up: true}]
"""


def test_scenario_resolves_all_v2_sections_relative_to_file(tmp_path: Path) -> None:
    path = tmp_path / "mission.yaml"
    path.write_text(BASE + """
npcs: [{id: visitor, room_id: office, position: [4, 5], role: visitor}]
cameras:
  - id: office-cam
    position: {building_id: main, floor_number: 0, x: 4, y: 5}
    facing_degrees: 90
    fov_degrees: 60
    range_tiles: 8
gadgets:
  visitor: [{type: jammer, id: radio, radius_tiles: 2, duration_ticks: 10}]
siem_rules: rules.yaml
adversary_playbooks: [exercise.yaml]
audio_overrides: [{event: DoorAccessed, sound: door_open}]
""", encoding="utf-8")
    (tmp_path / "rules.yaml").write_text("rules: []", encoding="utf-8")
    (tmp_path / "exercise.yaml").write_text(
        "observations: [{tick: 1, host: pc, kind: share_impact_reported, subject: reports}]", encoding="utf-8")
    spec, world, cameras, rules = load_scenario(path)
    visitor = next(actor for actor in world.actors if actor.id == "visitor")
    assert isinstance(visitor.inventory[0], Jammer)
    assert cameras[0].id == "office-cam"
    assert rules is not None
    assert spec.audio_overrides[0].sound == "door_open"
    reports: list[EndpointEvent] = []
    world.cabling.events.subscribe(EndpointEvent, reports.append)
    world.clock.advance()
    assert [report.subject for report in reports] == ["reports"]


@pytest.mark.parametrize("extra", [
    "gadgets: {unknown: []}", "gadgets: {player: [{type: jammer, id: radio}]}",
    "siem_rules: missing.yaml", "adversary_playbooks: [missing.yaml]",
    "audio_overrides: [{event: Unknown, sound: door_open}]", "unknown: true",
])
def test_cli_validates_each_file_and_returns_failure(tmp_path: Path, capsys: pytest.CaptureFixture[str],
                                                    extra: str) -> None:
    good, bad = tmp_path / "good.yaml", tmp_path / "bad.yaml"
    good.write_text(BASE, encoding="utf-8")
    bad.write_text(BASE + extra, encoding="utf-8")
    assert main([str(bad), str(good)]) == 1
    output = capsys.readouterr()
    assert str(bad) in output.err
    assert f"{good}: valid" in output.out
    assert main([str(good)]) == 0
