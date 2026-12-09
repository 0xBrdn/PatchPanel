from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
ADDON = ROOT / "scenarios" / "campaign" / "01-small-office-basement-addon.yaml"


def test_basement_addon_exists() -> None:
    assert ADDON.is_file()


def test_basement_addon_has_optional_objective_and_elevator_hint() -> None:
    raw = yaml.safe_load(ADDON.read_text(encoding="utf-8"))
    objectives = raw["optional_objectives"]
    assert len(objectives) >= 1
    assert objectives[0]["type"] == "reach_location"
    assert objectives[0].get("optional") is True
    assert "basement" in objectives[0]["id"].lower() or "basement" in str(
        objectives[0].get("room", "")
    ).lower()
    hints = raw["coach_hints"]
    assert any("elevator" in h.get("text", "").lower() for h in hints)
    elevators = raw["layout_addon"]["elevators"]
    assert elevators[0]["floors"] == [0, -1]
