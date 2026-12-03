from pathlib import Path

import pytest

from patchpanel.core.loader import SchemaError, load_yaml

pytestmark = pytest.mark.v1


def test_load_yaml(tmp_path: Path) -> None:
    path = tmp_path / "map.yaml"
    path.write_text("rooms:\n  - name: Office\n", encoding="utf-8")

    assert load_yaml(path) == {"rooms": [{"name": "Office"}]}


@pytest.mark.parametrize("source", ["", "- Office", "1: Office", "rooms: ["])
def test_invalid_document_reports_its_path(tmp_path: Path, source: str) -> None:
    path = tmp_path / "invalid.yaml"
    path.write_text(source, encoding="utf-8")

    with pytest.raises(SchemaError) as error:
        load_yaml(path)
    assert str(path) in str(error.value)
