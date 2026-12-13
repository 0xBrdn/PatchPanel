"""Generate the Godot campaign index from the campaign scenario files."""

from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "client" / "menu" / "campaign_pack.json"
SKIP = {"01-small-office-basement-addon"}  # add-on variant without layout; not a map node


def _title(stem: str) -> str:
    name = re.sub(r"^\d+-", "", stem).replace("-", " ")
    return name[:1].upper() + name[1:]


def build() -> dict:
    nodes = []
    campaign = sorted((ROOT / "scenarios" / "campaign").glob("*.yaml"))
    skirmishes = sorted((ROOT / "scenarios" / "skirmish").glob("*.yaml"))
    operations = sorted((ROOT / "scenarios" / "operations").glob("*.yaml"))
    previous = {}
    for path in campaign + skirmishes + operations:
        standalone = path.parent.name == "skirmish"
        if path.stem in SKIP:
            continue
        spec = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        idx = len(nodes)
        minutes = int(spec.get("estimated_minutes") or 0)
        track = "Classics"
        title = ("Skirmish   /   " if standalone else "") + (spec.get("title") or _title(path.stem))
        if path in operations:
            track = {"Blue": "Sentinel", "Red": "Phantom"}[spec["role"]]
            code, name = path.stem.split("-", 1)
            title = f"{code.upper()}   /   {name.replace('-', ' ').title()}"
        requires = [previous[track]] if not standalone and track in previous else []
        if not standalone:
            previous[track] = path.stem
        nodes.append(
            {
                "id": path.stem,
                "scenario": path.relative_to(ROOT).as_posix(),
                "standalone": standalone,
                "title": title,
                **({"track": track} if path in operations else {}),
                "plain_goal": spec.get("plain_goal") or str(spec.get("briefing", ""))[:80],
                "briefing": str(spec.get("briefing", "")),
                "duration_seconds": int(spec.get("duration_ms", 600_000)) // 1000,
                "difficulty": ("Story" if idx == 0 or (path in operations and not requires)
                               else "Expert" if minutes >= 40 or (path in operations and minutes >= 7)
                               else "Standard"),
                "role": spec.get("role") or "Blue",
                "concept_chips": list(spec.get("concept_chips") or []),
                "acceptance": [
                    str(o.get("id", "")) for o in spec.get("objectives", []) if isinstance(o, dict)
                ],
                "unlocked": not requires,
                "completed": False,
                "best_score": 0,
                "best_stealth": 0,
                "requires": requires,
            }
        )
    links = [
        {"source": n["requires"][0], "target": n["id"], "state": "locked"}
        for n in nodes
        if n["requires"]
    ]
    return {"schema_version": 1, "campaign_id": "main", "nodes": nodes, "links": links}


if __name__ == "__main__":
    OUT.write_text(json.dumps(build(), indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")
