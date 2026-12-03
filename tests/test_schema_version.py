from pathlib import Path

import pytest

from patchpanel.core.loader import SchemaError, load_yaml
from patchpanel.core.topology import load_world


@pytest.mark.parametrize("header", ["", "schema_version: 1\n", "schema_version: 2\n"])
def test_versions_load_the_same_map_payload(tmp_path: Path, header: str) -> None:
    path = tmp_path / "office.yaml"
    rooms = [{"id": "office", "name": "Office"}]
    path.write_text(header + "rooms: [{id: office, name: Office}]\n", encoding="utf-8")

    assert load_yaml(path) == {"rooms": rooms}
    assert load_world(path).rooms[0].id == "office"


@pytest.mark.parametrize("value", ["true", "false", "null", "'2'", "1.0", "[]", "{}"])
def test_version_requires_a_yaml_integer(tmp_path: Path, value: str) -> None:
    path = tmp_path / "map.yaml"
    path.write_text(f"schema_version: {value}\n", encoding="utf-8")

    with pytest.raises(SchemaError, match="schema_version must be an integer") as error:
        load_yaml(path)
    assert str(path) in str(error.value)


@pytest.mark.parametrize("version", [-1, 0, 3])
def test_unsupported_version_reports_supported_versions(tmp_path: Path, version: int) -> None:
    path = tmp_path / "map.yaml"
    path.write_text(f"schema_version: {version}\n", encoding="utf-8")

    with pytest.raises(SchemaError) as error:
        load_yaml(path)
    assert str(error.value) == f"{path}: unsupported schema_version {version}; supported versions are 1 and 2"
