from pathlib import Path

import pytest
import yaml

from patchpanel.core.loader import MAX_YAML_BYTES, SchemaError, load_yaml
from patchpanel.core.scenario import load_scenario


def test_yaml_limit_counts_bytes_before_parsing(tmp_path: Path) -> None:
    path = tmp_path / "map.yaml"
    header = "room: café\n#".encode()
    path.write_bytes(header.ljust(MAX_YAML_BYTES, b"x"))
    assert load_yaml(path) == {"room": "café"}
    with path.open("ab") as stream:
        stream.write(b"x")
    with pytest.raises(SchemaError, match="exceeds"):
        load_yaml(path)


@pytest.mark.parametrize("data", [b"room: !!python/tuple [1, 2]", b"room: \xff"])
def test_yaml_requires_safe_tags_and_utf8(tmp_path: Path, data: bytes) -> None:
    path = tmp_path / "map.yaml"
    path.write_bytes(data)
    with pytest.raises(SchemaError) as caught:
        load_yaml(path)
    assert str(path) in str(caught.value)


@pytest.mark.parametrize("field", ["topology", "siem_rules", "adversary_playbooks"])
@pytest.mark.parametrize("reference", ["../external.yaml", "link.yaml", "/external.yaml", r"C:\external.yaml"])
def test_scenario_references_stay_in_bundle(tmp_path: Path, field: str, reference: str) -> None:
    bundle = tmp_path / "custom"
    bundle.mkdir()
    (tmp_path / "external.yaml").write_text("rules: []")
    (bundle / "link.yaml").symlink_to(tmp_path / "external.yaml")
    data = {"duration_ms": 1000, "objectives": [{"type": "reach_location", "id": "arrive", "room": "office"}],
            field: [reference] if field == "adversary_playbooks" else reference}
    if field == "topology":
        data["layout"] = {"rooms": {}, "racks": {}, "jacks": {}}
    scenario = bundle / "mission.yaml"
    scenario.write_text(yaml.safe_dump(data))
    with pytest.raises(SchemaError, match="reference"):
        load_scenario(scenario)


def test_skirmish_can_reference_shared_scenario_rules(tmp_path: Path) -> None:
    bundle = tmp_path / "scenarios"
    (bundle / "skirmish").mkdir(parents=True)
    (bundle / "rules").mkdir()
    (bundle / "rules/shared.yaml").write_text("rules: []")
    path = bundle / "skirmish/mission.yaml"
    path.write_text("duration_ms: 1000\nobjectives: [{type: reach_location, id: arrive, room: office}]\n"
                    "siem_rules: ../rules/shared.yaml\n")
    assert load_scenario(path)[3] is not None
