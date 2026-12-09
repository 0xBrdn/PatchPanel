from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
IT = ["racks", "ups", "crac", "cable_trays"]

def test_it_props_and_manifest() -> None:
    manifest = yaml.safe_load((ROOT / "assets/manifest.yaml").read_text(encoding="utf-8"))
    ids = {a.get("id") for a in manifest.get("assets", [])}
    for name in IT:
        path = ROOT / "assets/props" / f"{name}.yaml"
        assert path.is_file()
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        assert raw["catalog"] == "it"
        assert name in ids
        if name in ("racks", "cable_trays"):
            assert raw.get("cabling_visible") is True
