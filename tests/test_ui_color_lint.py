import re
from pathlib import Path

UI_DIR = Path(__file__).resolve().parents[1] / "client" / "ui"
HARDCODED_COLOR = re.compile(r"Color\s*\(|#[0-9a-fA-F]{6,8}")


def test_client_ui_scripts_use_palette_tokens_without_hardcoded_colors() -> None:
    for path in sorted(UI_DIR.rglob("*.gd")):
        text = path.read_text(encoding="utf-8")
        assert not HARDCODED_COLOR.search(text), f"Hardcoded color found in {path.name}"
