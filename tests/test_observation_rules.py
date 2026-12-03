from pathlib import Path

import pytest

from patchpanel.core.detection.observations import ContextFlag, load_observation_rules
from patchpanel.core.loader import SchemaError
from patchpanel.core.npc import NPC, Role

RULES = Path(__file__).resolve().parents[1] / "scenarios/rules/observations.yaml"


def test_restricted_entry_combines_observer_role_and_subject_context() -> None:
    rules = load_observation_rules(RULES)
    guard = NPC("lee", "hall", (0, 0), role=Role.SECURITY_GUARD)
    escorted = frozenset({ContextFlag.ESCORTED})
    assert rules.observe(guard, "restricted_zone_entry", subject=Role.VISITOR, context=escorted) == 13.5
    assert rules.observe(guard, "restricted_zone_entry", subject=Role.EMPLOYEE, context=escorted) == 45
    assert rules.observe(guard, "restricted_zone_entry", context=frozenset({ContextFlag.HAS_BADGE})) == 0
    assert guard.suspicion.score == 58.5


def test_it_witness_recognizes_missing_vest() -> None:
    rules = load_observation_rules(RULES)
    technician = NPC("lee", "lab", (0, 0), role=Role.IT_TECHNICIAN)
    employee = NPC("kim", "lab", (1, 0), role=Role.EMPLOYEE)
    assert rules.observe(technician, "rack_opened", context=frozenset({ContextFlag.IT_VEST})) == 0
    assert rules.observe(technician, "rack_opened") == 45
    assert rules.observe(employee, "rack_opened") == 30


def test_custom_yaml_controls_scoring(tmp_path: Path) -> None:
    path = tmp_path / "custom.yaml"
    path.write_text("rules: {signal: {points: 12, modifiers: [{observer: cleaner, factor: 2}]}}")
    rules = load_observation_rules(path)
    cleaner = NPC("kim", "lab", (1, 0), role=Role.CLEANER)
    assert rules.observe(cleaner, "signal") == 24


@pytest.mark.parametrize("modifier", ["{factor: -1}", "{factor: 1, context: typo}", "{factor: 1, observer: typo}"])
def test_invalid_rules_report_path(tmp_path: Path, modifier: str) -> None:
    path = tmp_path / "invalid.yaml"
    path.write_text(f"rules: {{signal: {{points: 3, modifiers: [{modifier}]}}}}")
    with pytest.raises(SchemaError, match="invalid.yaml"):
        load_observation_rules(path)
