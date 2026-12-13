"""Keep prototypes and test helpers out of the shipped Godot scene graph."""

import re
from pathlib import Path

CLIENT = Path(__file__).resolve().parents[1] / "client"
RESOURCE = re.compile(r"res://([\w./-]+\.(?:gd|tscn|gdshader|gdshaderinc))\b")


def test_runtime_resources_reachable_from_project():
    # The client references scripts, packed scenes and shaders with explicit
    # res:// paths. Audio cue names, imports and editor caches are separate.
    reachable = set()
    pending = [Path("project.godot")]
    while pending:
        path = pending.pop()
        if path in reachable:
            continue
        reachable.add(path)
        assert path.parts[0] != "tests", path
        text = (CLIENT / path).read_text(encoding="utf-8")
        pending.extend(Path(match) for match in RESOURCE.findall(text))

    runtime = {
        file.relative_to(CLIENT)
        for file in CLIENT.rglob("*")
        if file.suffix in {".gd", ".tscn", ".gdshader", ".gdshaderinc"}
        and file.relative_to(CLIENT).parts[0] not in {"tests", ".godot"}
    }
    assert not runtime - reachable
