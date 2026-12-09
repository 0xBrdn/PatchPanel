from __future__ import annotations

from pathlib import Path

from patchpanel.ui.display_names import (
    RESTRICTED,
    display_name,
    find_restricted_terms,
    load_mapping,
    sanitize_ui_text,
)

ROOT = Path(__file__).resolve().parents[1]


def test_mapping_replaces_restricted_marks() -> None:
    data = load_mapping()
    replacements = data["replacements"]
    for term in RESTRICTED:
        assert term in replacements
        assert term not in str(replacements[term])


def test_sanitize_ui_text_strips_trademarks() -> None:
    raw = "Open Wireshark on IOS then run Responder with Impacket"
    clean = sanitize_ui_text(raw)
    assert find_restricted_terms(clean) == []
    assert "Packet Inspector" in clean
    assert "NetOS" in clean


def test_display_helpers() -> None:
    assert display_name("packet_inspector") == "Packet Inspector"
    assert display_name("usb_injector") == "USB Injector"


def test_repo_ui_strings_avoid_restricted_marks() -> None:
    roots = [ROOT / "client", ROOT / "assets" / "display_names.yaml"]
    hits: list[str] = []
    for root in roots:
        if root.is_file():
            text = root.read_text(encoding="utf-8", errors="ignore")
            if root.name == "display_names.yaml":
                continue
            for term in RESTRICTED:
                if term in text:
                    hits.append(f"{root}:{term}")
            continue
        if not root.is_dir():
            continue
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            if path.suffix.lower() not in {".gd", ".tscn", ".json", ".md", ".yaml", ".yml", ".txt"}:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            for term in RESTRICTED:
                if term in text:
                    hits.append(f"{path.relative_to(ROOT)}:{term}")
    assert hits == []
