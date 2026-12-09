from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
SEC = ["cameras", "lit_badge_readers", "projectors", "signage", "exits"]

def test_security_meeting_props_and_manifest() -> None:
    manifest = yaml.safe_load((ROOT / "assets/manifest.yaml").read_text(encoding="utf-8"))
    ids = {a.get("id") for a in manifest.get("assets", [])}
    for name in SEC:
        path = ROOT / "assets/props" / f"{name}.yaml"
        assert path.is_file()
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        assert raw["id"] == name
        assert name in ids
