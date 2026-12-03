from pathlib import Path

import pytest

from patchpanel.core.npc import NPC, BehaviorState, Role
from patchpanel.core.topology import World, load_world, save_world
from patchpanel.core.world import Room


@pytest.mark.parametrize("activity", [BehaviorState.WORKING, BehaviorState.ON_BREAK, BehaviorState.PATROLLING])
def test_routine_can_be_interrupted_and_resumed(activity: BehaviorState) -> None:
    npc = NPC("lee", "lobby", (0, 0), role=Role.EMPLOYEE)
    assert npc.state is BehaviorState.IDLE
    for target in (BehaviorState.WALKING, activity, BehaviorState.INVESTIGATING, BehaviorState.CHASING,
                   BehaviorState.INVESTIGATING, BehaviorState.WALKING, activity, BehaviorState.IDLE):
        npc.transition_to(target)
        assert npc.state is target


def test_rejected_transition_preserves_state() -> None:
    npc = NPC("kim", "hall", (0, 0), role=Role.SECURITY_GUARD)
    npc.transition_to(BehaviorState.CHASING)
    npc.transition_to(BehaviorState.CHASING)
    with pytest.raises(ValueError, match="chasing to on_break"):
        npc.transition_to(BehaviorState.ON_BREAK)
    assert npc.state is BehaviorState.CHASING


def test_world_restores_current_behavior(tmp_path: Path) -> None:
    npc = NPC("kim", "hall", (1, 0), role=Role.SECURITY_GUARD)
    npc.transition_to(BehaviorState.PATROLLING)
    path = tmp_path / "office.yaml"
    save_world(World([Room("hall", "Hall")], actors=[npc]), path)
    assert load_world(path).actors == [npc]
