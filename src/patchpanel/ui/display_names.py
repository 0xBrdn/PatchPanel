from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_PATH = ROOT / "assets" / "display_names.yaml"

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


@lru_cache(maxsize=1)
def load_mapping(path: str | None = None) -> dict[str, Any]:
    target = Path(path) if path else DEFAULT_PATH
    data = yaml.safe_load(target.read_text(encoding="utf-8")) or {}
    return data


def display_name(key: str, default: str | None = None) -> str:
    data = load_mapping()
    table = data.get("display") or {}
    if key in table:
        return str(table[key])
    replacements = data.get("replacements") or {}
    if key in replacements:
        return str(replacements[key])
    return default if default is not None else key


def sanitize_ui_text(text: str) -> str:
    out = text
    replacements = (load_mapping().get("replacements") or {})
    for bad, good in replacements.items():
        out = out.replace(str(bad), str(good))
    return out


def find_restricted_terms(text: str) -> list[str]:
    hits = []
    for term in RESTRICTED:
        if term in text:
            hits.append(term)
    return hits
