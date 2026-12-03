import tomllib
from pathlib import Path
import pytest

pytestmark = pytest.mark.v1



def test_project_name() -> None:
    metadata = Path(__file__).resolve().parents[1] / "pyproject.toml"
    with metadata.open("rb") as file:
        assert tomllib.load(file)["project"]["name"] == "patchpanel"
