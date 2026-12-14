"""Protect the player-facing links and mission directory against content drift."""

import json
import re
from pathlib import Path
from typing import get_args, get_type_hints

from patchpanel.bridge.schema import GameAction

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


def test_documentation_local_links():
    pages = [ROOT / "README.md", ROOT / "CREDITS.md", *DOCS.rglob("*.md")]
    for page in pages:
        text = page.read_text(encoding="utf-8")
        for url in re.findall(r'(?:\]\(|(?:href|src)=")([^"\s)]+)', text):
            path = url.split("#")[0]
            if path and "://" not in path:
                assert (page.parent / path).exists(), (page.name, url)


def test_field_guide_matches_playable_missions():
    guide = (DOCS / "gameplay.md").read_text(encoding="utf-8")
    rows = re.findall(
        r"\]\(\.\./(scenarios/[^)]+\.yaml)\) \| (\w+) \| (\d+):(\d\d) \|", guide
    )
    pack = json.loads(
        (ROOT / "client/menu/campaign_pack.json").read_text(encoding="utf-8")
    )
    expected = {
        node["scenario"]: (node["role"], node["duration_seconds"])
        for node in pack["nodes"]
    }
    assert len(rows) == len(expected)
    assert {path: (role, int(m) * 60 + int(s)) for path, role, m, s in rows} == expected


def test_bridge_reference_includes_game_actions():
    reference = (DOCS / "bridge-protocol.md").read_text(encoding="utf-8")
    for operation in get_args(get_type_hints(GameAction)["operation"]):
        assert f"`{operation}`" in reference


def test_readme_trailer_and_release_assets():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    notes = (DOCS / "release-notes.md").read_text(encoding="utf-8")
    version = notes.splitlines()[0].removeprefix("# PatchPanel ")
    release = f"https://github.com/0xBrdn/PatchPanel/releases/download/v{version}/"
    downloads = re.findall(r'href="([^"]+)"|\]\((https://[^)]+)\)', readme)
    links = {html or md for html, md in downloads}
    for platform in ("Linux-x86_64.tar.gz", "macOS-arm64.zip", "Windows-x86_64.zip"):
        archive = f"PatchPanel-{version}-{platform}"
        assert archive in notes and release + archive in links
    for name in ("SHA256SUMS", "PatchPanel-Screenshots.zip"):
        assert release + name in links
    media = "https://media.githubusercontent.com/media/0xBrdn/PatchPanel/main/docs/media/"
    for name in ("PatchPanel-Pulse.mp4", "pulse-40s.gif"):
        assert media + name in links
        assert (DOCS / "media" / name).is_file()
    video = media + "PatchPanel-Pulse.mp4"
    assert readme.count(f'href="{video}"') == 2
    assert 'src="docs/media/pulse-40s.gif"' in readme
    assert 'srcset="docs/media/pulse-40s.webp"' in readme


def test_readme_animation_covers_full_trailer():
    # WebP animation frames can merge when adjacent images are identical.
    # Check elapsed time in milliseconds instead of assuming a frame count.
    data = (DOCS / "media/pulse-40s.webp").read_bytes()
    assert data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    offset = 12
    duration = 0
    while offset < len(data):
        kind = data[offset : offset + 4]
        size = int.from_bytes(data[offset + 4 : offset + 8], "little")
        if kind == b"ANMF":
            duration += int.from_bytes(data[offset + 20 : offset + 23], "little")
        offset += 8 + size + size % 2
    assert offset == len(data)
    assert duration == 40_000
