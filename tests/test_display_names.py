"""Keep product-specific names out of player-facing text."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESTRICTED = {
    "Cisco",
    "IOS",
    "Wireshark",
    "Rubber Ducky",
    "Responder",
    "Impacket",
    "Kerberos",
    "Nmap",
    "Metasploit",
}


def test_repo_ui_strings_avoid_restricted_marks() -> None:
    hits = []
    for path in (ROOT / "client").rglob("*"):
        if not path.is_file() or path.suffix.lower() not in {".gd", ".tscn", ".json", ".md", ".yaml", ".yml", ".txt"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        hits.extend(f"{path.relative_to(ROOT)}:{term}" for term in RESTRICTED if term in text)
    assert hits == []
