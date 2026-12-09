from pathlib import Path

import msgspec
import pytest

from patchpanel.core.scenario import ScenarioSpec, load_scenario

ROOT = Path(__file__).resolve().parents[1]
CAMPAIGN = ROOT / "scenarios" / "campaign"


def test_scenario_spec_accepts_v3_metadata() -> None:
    data = {
        "duration_ms": 1000,
        "objectives": [{"type": "link_state", "id": "uplink", "device": "desk-pc", "port": "eth0", "up": True}],
        "briefing": "Fix the link",
        "plain_goal": "Restore desk connectivity",
        "concept_chips": ["VLAN", "patching"],
        "estimated_minutes": 15,
    }
    spec = msgspec.convert(data, type=ScenarioSpec)
    assert spec.plain_goal == "Restore desk connectivity"
    assert spec.concept_chips == ("VLAN", "patching")
    assert spec.estimated_minutes == 15


def test_legacy_scenario_without_v3_fields_still_loads() -> None:
    data = {
        "duration_ms": 1000,
        "objectives": [{"type": "link_state", "id": "uplink", "device": "desk-pc", "port": "eth0", "up": True}],
        "briefing": "Legacy",
    }
    spec = msgspec.convert(data, type=ScenarioSpec)
    assert spec.plain_goal == ""
    assert spec.concept_chips == ()
    assert spec.estimated_minutes == 0


@pytest.mark.parametrize("path", sorted(p for p in CAMPAIGN.glob("*.yaml") if "addon" not in p.name))
def test_all_campaign_scenarios_load(path: Path) -> None:
    spec, world, _cameras, _rules = load_scenario(path)
    assert spec.duration_ms > 0
    assert len(spec.objectives) >= 1
    assert isinstance(spec.plain_goal, str)
    assert isinstance(spec.concept_chips, tuple)
    assert spec.estimated_minutes >= 0
    assert world is not None
