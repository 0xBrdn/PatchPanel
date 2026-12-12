from pathlib import Path

import pytest
import yaml

from patchpanel.core.decor import DecorLight, load_decor_catalog
from patchpanel.core.loader import SchemaError


def write_catalog(path: Path, **fields: object) -> Path:
    item = {"decor_id": "panel", "footprint": [2, 1], "collision": True}
    path.write_text(yaml.safe_dump({"schema_version": 2, "decor": [item | fields]}), encoding="utf-8")
    return path


def test_catalog_loads_tile_dimensions_and_optional_emissions(tmp_path: Path) -> None:
    path = write_catalog(tmp_path / "decor.yaml")
    panel = load_decor_catalog(path)["panel"]
    assert panel.footprint == (2, 1) and panel.collision
    assert (panel.interactive, panel.light, panel.noise, panel.sound) == (False, None, 0, None)
    write_catalog(path, interactive=True, noise=0.4, sound="hum",
                  light={"radius_tiles": 3, "intensity": 0.7, "color": "#aabbcc"})
    panel = load_decor_catalog(path, sound_ids={"hum"})["panel"]
    assert panel.interactive and panel.noise == 0.4 and panel.sound == "hum"
    assert panel.light == DecorLight(3, 0.7, "#aabbcc")
    with pytest.raises(SchemaError, match="unknown sound"):
        load_decor_catalog(path, sound_ids=set())


def test_editor_catalogs_use_unique_decor_ids() -> None:
    root = Path(__file__).resolve().parents[1] / "assets/decor"
    catalog: set[str] = set()
    for path in sorted(root.glob("*.yaml")):
        entries = load_decor_catalog(path)
        assert not catalog.intersection(entries), path
        catalog.update(entries)
    assert {"desk", "server_rack", "badge_reader"} <= catalog


@pytest.mark.parametrize("fields", [
    {"decor_id": " "}, {"footprint": [0, 1]}, {"footprint": [1]},
    {"collision": 1}, {"interactive": "yes"}, {"noise": float("nan")}, {"sound": " "},
    {"light": {"radius_tiles": float("inf"), "intensity": 1}},
    {"light": {"radius_tiles": 1, "intensity": 2}}, {"unknown": 1},
])
def test_invalid_decor_is_rejected(tmp_path: Path, fields: dict[str, object]) -> None:
    with pytest.raises(SchemaError):
        load_decor_catalog(write_catalog(tmp_path / "decor.yaml", **fields))


def test_duplicate_decor_ids_are_rejected(tmp_path: Path) -> None:
    path = write_catalog(tmp_path / "decor.yaml")
    data = yaml.safe_load(path.read_text())
    data["decor"] *= 2
    path.write_text(yaml.safe_dump(data))
    with pytest.raises(SchemaError, match="duplicate decor ID"):
        load_decor_catalog(path)
