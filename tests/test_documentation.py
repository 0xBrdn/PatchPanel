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
    for name in ("PatchPanel-Pulse.mp4", "pulse-preview.gif"):
        assert media + name in links
        assert (DOCS / "media" / name).is_file()
    video = media + "PatchPanel-Pulse.mp4"
    assert f'<a href="{video}"><img src="docs/media/trailer.webp"' in readme
    assert readme.count(f'href="{video}"') == 2
    assert (DOCS / "media/trailer.webp").stat().st_size < 3 * 1024 * 1024
    with (DOCS / "media/trailer.webp").open("rb") as stream:
        header = stream.read(64)
    assert header[8:12] == b"WEBP" and b"ANIM" in header
