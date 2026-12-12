"""Generate client/menu/campaign_pack.json from scenarios/campaign/*.yaml (V3 M37.5/M37.8)."""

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
    for path in campaign + skirmishes:
        standalone = path.parent.name == "skirmish"
        if path.stem in SKIP:
            continue
        spec = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        idx = len(nodes)
        minutes = int(spec.get("estimated_minutes") or 0)
        nodes.append(
            {
                "id": path.stem,
                "scenario": path.relative_to(ROOT).as_posix(),
                "standalone": standalone,
                "title": ("Skirmish   /   " if standalone else "") + (spec.get("title") or _title(path.stem)),
                "plain_goal": spec.get("plain_goal") or str(spec.get("briefing", ""))[:80],
                "briefing": str(spec.get("briefing", "")),
                "estimated_minutes": minutes,
                "difficulty": "Story" if idx == 0 else ("Expert" if minutes >= 40 else "Standard"),
                "role": spec.get("role") or "Blue",
                "concept_chips": list(spec.get("concept_chips") or []),
                "acceptance": [
                    str(o.get("id", "")) for o in spec.get("objectives", []) if isinstance(o, dict)
                ],
                "unlocked": standalone or idx == 0,
                "completed": False,
                "best_score": 0,
                "best_stealth": 0,
                "requires": [nodes[-1]["id"]] if nodes and not standalone else [],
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
