from pathlib import Path

from patchpanel.core.scenario import load_scenario

ROOT = Path(__file__).resolve().parents[1]
DAY_ONE = ROOT / "scenarios" / "campaign" / "00-day-one.yaml"


def test_day_one_file_exists() -> None:
    assert DAY_ONE.is_file()


def test_day_one_loads_and_has_eight_onboarding_steps() -> None:
    import yaml

    raw = yaml.safe_load(DAY_ONE.read_text(encoding="utf-8"))
    assert raw["plain_goal"]
    assert raw["estimated_minutes"] <= 5
    steps = raw["onboarding"]["steps"]
    assert len(steps) == 8
    assert raw["onboarding"]["mandatory_first_launch"] is True
    assert raw["onboarding"]["skippable_after_first"] is True
    ids = [s["id"] for s in steps]
    assert ids[0] == "look_around"
    assert ids[-1] == "confirm_link"
    assert len(set(ids)) == 8


def test_day_one_scenario_loads_via_loader() -> None:
    spec, world, _cameras, _rules = load_scenario(DAY_ONE)
    assert spec.duration_ms == 300_000
    assert spec.estimated_minutes == 5
    assert len(spec.objectives) >= 1
    assert world is not None
