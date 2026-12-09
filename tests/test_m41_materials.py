from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
MATS = ["carpet", "tile", "concrete", "raised_floor", "metal_grating", "steel_wall"]

def test_materials_and_manifest() -> None:
    manifest = yaml.safe_load((ROOT / "assets/manifest.yaml").read_text(encoding="utf-8"))
    ids = {a.get("id") for a in manifest.get("assets", []) if isinstance(a, dict)}
    for name in MATS:
        path = ROOT / "assets/materials" / f"{name}.yaml"
        assert path.is_file()
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        assert raw["token"].startswith("steel_")
        assert name in ids
    assert (ROOT / "client/decor/material_library.gd").is_file()
