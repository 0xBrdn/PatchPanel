#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "assets" / "manifest.yaml"
CREDITS = ROOT / "CREDITS.md"
ALLOWED_LICENSES = {
    "own-made",
    "cc0",
    "cc-by-4.0",
    "mit",
    "ofl",
    "apache-2.0",
    "bsd-2-clause",
    "bsd-3-clause",
}


def load_manifest(manifest: Path) -> list[dict]:
    if not manifest.is_file():
        raise SystemExit(f"missing manifest: {manifest}")
    data = yaml.safe_load(manifest.read_text(encoding="utf-8")) or {}
    assets = data.get("assets") or []
    if not isinstance(assets, list):
        raise SystemExit("manifest assets must be a list")
    return assets


def audit() -> list[str]:
    return _audit(MANIFEST) + _audit(ROOT / "client" / "manifest.yaml")


def _audit(manifest: Path) -> list[str]:
    problems: list[str] = []
    assets = load_manifest(manifest)
    credits_text = CREDITS.read_text(encoding="utf-8") if CREDITS.is_file() else ""
    for entry in assets:
        if not isinstance(entry, dict):
            problems.append(f"non-object asset entry: {entry!r}")
            continue
        path = str(entry.get("path", "")).strip()
        license_name = str(entry.get("license", "")).strip().lower()
        source = str(entry.get("source", "")).strip()
        if not path:
            problems.append("asset missing path")
            continue
        if not license_name:
            problems.append(f"{path}: missing license")
        elif license_name not in ALLOWED_LICENSES:
            problems.append(f"{path}: unsupported license {license_name}")
        if not source:
            problems.append(f"{path}: missing source")
        target = manifest.parent / path
        if not target.is_file():
            problems.append(f"{path}: file missing on disk")
        if path and path not in credits_text and license_name not in {"own-made", "cc0"}:
            problems.append(f"{path}: not mentioned in CREDITS.md")
    return problems


def main() -> int:
    problems = audit()
    if problems:
        print("license audit failed:")
        for item in problems:
            print(f" - {item}")
        return 1
    print("license audit ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
