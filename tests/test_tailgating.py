import pytest

from patchpanel.core.actor import Actor, Badge
from patchpanel.core.clock import SimClock
from patchpanel.core.events import EventBus
from patchpanel.core.npc import NPC, Role
from patchpanel.core.npc.tailgating import Tailgated, Tailgating
from patchpanel.core.rng import RandomStreams
from patchpanel.core.world import Door


@pytest.fixture
def simulation() -> tuple[SimClock, EventBus, Tailgating]:
    clock, events = SimClock(), EventBus()
    chances = dict.fromkeys(Role, 0.0)
    chances[Role.EMPLOYEE] = 1.0
    return clock, events, Tailgating(clock, events, RandomStreams(7).stream("reactions"),
                                     window_ticks=2, reaction_chances=chances)


@pytest.mark.parametrize(("role", "noticed"), [(Role.EMPLOYEE, True), (Role.CLEANER, False)])
def test_follow_uses_a_window_once_and_reports_reaction(simulation: tuple[SimClock, EventBus, Tailgating], role: Role, noticed: bool) -> None:
    clock, events, mechanic = simulation
    reactions: list[Tailgated] = []
    events.subscribe(Tailgated, reactions.append)
    door = Door("gate", "hall", "lab", locked=True)
    npc = NPC("lee", "hall", (2, 0), [Badge("staff", 1)], role=role)
    assert npc.move_through(door, (3, 0), events)
    clock.advance()
    follower = Actor("player", "hall", (0, 0))
    assert not mechanic.follow(follower, door.id)
    follower.position = (1, 0)
    assert mechanic.follow(follower, door.id)
    assert (follower.room_id, follower.position) == ("lab", (3, 0))
    assert door.locked
    assert not mechanic.follow(Actor("other", "hall", (2, 0)), door.id)
    assert reactions == [Tailgated("player", "lee", "gate", noticed)]


def test_window_requires_badge_crossing_and_expires_at_deadline(simulation: tuple[SimClock, EventBus, Tailgating]) -> None:
    clock, events, mechanic = simulation
    door = Door("gate", "hall", "lab")
    npc = NPC("lee", "hall", (0, 0), role=Role.CLEANER)
    assert npc.move_through(door, (1, 0), events)
    assert mechanic.opportunity(door.id) is None
    door.locked = True
    assert not npc.move_through(door, (0, 0), events)
    assert mechanic.opportunity(door.id) is None
    npc.inventory.append(Badge("staff", 1))
    assert npc.move_through(door, (0, 0), events)
    assert not mechanic.follow(Actor("player", "hall", (1, 0)), door.id)
    clock.advance()
    assert mechanic.opportunity(door.id).expires_at_tick == 2
    clock.advance()
    assert not mechanic.follow(Actor("player", "lab", (1, 0)), door.id)
