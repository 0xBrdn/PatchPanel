import pytest

from patchpanel.core.actor import Actor
from patchpanel.core.detection.guards import GuardResponse, IDChallenge
from patchpanel.core.events import AlertRaised, EventBus
from patchpanel.core.npc import NPC, BehaviorState, Clothing, Role
from patchpanel.core.spatial.grid import Surface, Tile, TileGrid

GRID = TileGrid(((Tile(Surface.TILE),) * 5,) * 3)


def test_radio_report_leads_to_last_known_tile_then_local_search() -> None:
    guard = NPC("lee", "hall", (0, 1), role=Role.SECURITY_GUARD)
    events = EventBus()
    response = GuardResponse(guard, events)
    events.publish(AlertRaised("kim", "noise", "hall", (2, 1), 0))
    assert guard.state is BehaviorState.INVESTIGATING
    visited = []
    for _ in range(16):
        response.advance(GRID)
        visited.append(guard.position)
        if guard.state is BehaviorState.IDLE:
            break
    assert visited[:3] == [(1, 1), (2, 1), (2, 0)]
    assert {(3, 1), (2, 2), (1, 1)} <= set(visited[3:])
    assert guard.state is BehaviorState.IDLE


@pytest.mark.parametrize(("vest", "pretext", "passes"), [
    (True, "task-a", True), (False, "task-a", False), (True, "task-b", False),
])
def test_challenge_checks_disguise_and_pretext(vest: bool, pretext: str, passes: bool) -> None:
    guard = NPC("lee", "hall", (0, 1), role=Role.SECURITY_GUARD)
    response = GuardResponse(guard, EventBus())
    response.investigate((1, 1))
    subject = Actor("player", "hall", (4, 1))
    check = IDChallenge(Clothing(it_vest=True), "task-a")
    with pytest.raises(ValueError, match="within reach"):
        response.challenge(subject, check, Clothing(it_vest=vest), pretext)
    subject.position = (1, 1)
    assert response.challenge(subject, check, Clothing(it_vest=vest), pretext) == passes
    if passes:
        assert guard.state is BehaviorState.IDLE
    else:
        assert guard.state is BehaviorState.CHASING
        subject.position = (3, 1)
        response.advance(GRID, visible_subject=subject)
        assert guard.position == (1, 1)
        subject.position = (0, 0)
        response.advance(GRID)
        assert guard.state is BehaviorState.INVESTIGATING
        assert guard.position == (2, 1)
