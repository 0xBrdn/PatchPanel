"""Campaign progress state for the Godot presentation client.

Read-only snapshot of completed missions and progressive unlock rules.
Does not mutate simulation world state.
"""

from __future__ import annotations

from typing import Annotated, Literal

import msgspec

SCHEMA_VERSION = 1

RoleName = Literal["Blue", "Red"]
Difficulty = Literal["Story", "Standard", "Expert"]


class MissionNode(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    id: str
    title: str
    plain_goal: str = ""
    estimated_minutes: Annotated[int, msgspec.Meta(ge=0)] = 0
    difficulty: Difficulty = "Standard"
    role: RoleName | None = None
    concept_chips: tuple[str, ...] = ()
    unlocked: bool = False
    completed: bool = False
    best_score: Annotated[int, msgspec.Meta(ge=0)] = 0
    best_stealth: Annotated[int, msgspec.Meta(ge=0, le=100)] = 0
    requires: tuple[str, ...] = ()


class CampaignLink(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    source: str
    target: str
    state: Literal["locked", "available", "ok"] = "locked"


class CampaignProgress(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    schema_version: Literal[1] = SCHEMA_VERSION
    campaign_id: str = "main"
    nodes: tuple[MissionNode, ...] = ()
    links: tuple[CampaignLink, ...] = ()
    active_mission_id: str | None = None


def apply_unlock_rules(progress: CampaignProgress) -> CampaignProgress:
    completed = {n.id for n in progress.nodes if n.completed}
    new_nodes: list[MissionNode] = []
    for node in progress.nodes:
        unlocked = node.completed or not node.requires or all(r in completed for r in node.requires)
        if not node.requires:
            unlocked = True
        new_nodes.append(
            MissionNode(
                id=node.id,
                title=node.title,
                plain_goal=node.plain_goal,
                estimated_minutes=node.estimated_minutes,
                difficulty=node.difficulty,
                role=node.role,
                concept_chips=node.concept_chips,
                unlocked=unlocked,
                completed=node.completed,
                best_score=node.best_score,
                best_stealth=node.best_stealth,
                requires=node.requires,
            )
        )
    completed = {n.id for n in new_nodes if n.completed}
    unlocked_ids = {n.id for n in new_nodes if n.unlocked}
    new_links: list[CampaignLink] = []
    for link in progress.links:
        if link.target in completed and link.source in completed:
            state: Literal["locked", "available", "ok"] = "ok"
        elif link.target in unlocked_ids and link.source in completed:
            state = "available"
        elif link.source in unlocked_ids and link.target in unlocked_ids:
            state = "available"
        else:
            state = "locked"
        new_links.append(CampaignLink(source=link.source, target=link.target, state=state))
    return CampaignProgress(
        schema_version=progress.schema_version,
        campaign_id=progress.campaign_id,
        nodes=tuple(new_nodes),
        links=tuple(new_links),
        active_mission_id=progress.active_mission_id,
    )


def mark_mission_complete(
    progress: CampaignProgress,
    mission_id: str,
    *,
    score: int = 0,
    stealth: int = 0,
) -> CampaignProgress:
    nodes: list[MissionNode] = []
    for node in progress.nodes:
        if node.id != mission_id:
            nodes.append(node)
            continue
        nodes.append(
            MissionNode(
                id=node.id,
                title=node.title,
                plain_goal=node.plain_goal,
                estimated_minutes=node.estimated_minutes,
                difficulty=node.difficulty,
                role=node.role,
                concept_chips=node.concept_chips,
                unlocked=True,
                completed=True,
                best_score=max(node.best_score, score),
                best_stealth=max(node.best_stealth, stealth),
                requires=node.requires,
            )
        )
    updated = CampaignProgress(
        schema_version=progress.schema_version,
        campaign_id=progress.campaign_id,
        nodes=tuple(nodes),
        links=progress.links,
        active_mission_id=progress.active_mission_id,
    )
    return apply_unlock_rules(updated)


def default_campaign() -> CampaignProgress:
    nodes = (
        MissionNode(
            id="ch0",
            title="Day One",
            plain_goal="Plug a cable and assign a VLAN",
            estimated_minutes=5,
            difficulty="Story",
            role="Blue",
            concept_chips=("VLAN", "patching"),
            unlocked=True,
            requires=(),
        ),
        MissionNode(
            id="ch1",
            title="Small Office",
            plain_goal="Restore the desk link and staff VLAN",
            estimated_minutes=15,
            difficulty="Standard",
            role="Blue",
            concept_chips=("VLAN", "trunk"),
            requires=("ch0",),
        ),
        MissionNode(
            id="ch2",
            title="VLANs and Perimeter",
            plain_goal="Segment the network and harden the edge",
            estimated_minutes=25,
            difficulty="Standard",
            role="Blue",
            concept_chips=("ACL", "802.1X"),
            requires=("ch1",),
        ),
    )
    links = (
        CampaignLink(source="ch0", target="ch1", state="locked"),
        CampaignLink(source="ch1", target="ch2", state="locked"),
    )
    return apply_unlock_rules(
        CampaignProgress(campaign_id="main", nodes=nodes, links=links, active_mission_id="ch0")
    )


def encode_campaign_progress(progress: CampaignProgress) -> bytes:
    return msgspec.json.encode(progress)


def decode_campaign_progress(data: bytes) -> CampaignProgress:
    return msgspec.json.decode(data, type=CampaignProgress)
