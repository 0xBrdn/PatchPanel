from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
OFFICE = ["plants", "coffee_machine", "vending", "printers", "lockers", "whiteboards"]

def test_office_props_and_manifest() -> None:
    manifest = yaml.safe_load((ROOT / "assets/manifest.yaml").read_text(encoding="utf-8"))
    ids = {a.get("id") for a in manifest.get("assets", [])}
    for name in OFFICE:
        path = ROOT / "assets/props" / f"{name}.yaml"
        assert path.is_file()
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        assert raw["id"] == name
        assert raw["license"] in {"own-made", "CC0", "MIT", "OFL"}
        assert name in ids
