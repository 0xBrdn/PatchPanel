import pytest

from patchpanel.core.actor import Actor, Badge
from patchpanel.core.cabling import EthernetCable
from patchpanel.core.events import DoorAccessed, EventBus, PhysicalEvent
from patchpanel.core.world import Door

pytestmark = pytest.mark.v1


def test_unlocked_door_allows_travel_in_both_directions() -> None:
    actor = Actor("player", "hall", (1, 0))
    door = Door("office-door", "hall", "office")
    events = EventBus()

    assert actor.move_through(door, (5, 2), events)
    assert (actor.room_id, actor.position) == ("office", (5, 2))
    assert actor.move_through(door, (1, 0), events)
    assert (actor.room_id, actor.position) == ("hall", (1, 0))


@pytest.mark.parametrize(("levels", "granted"), [([], False), ([1], False), ([2, 0], True)])
def test_locked_door_checks_carried_badges(levels: list[int], granted: bool) -> None:
    actor = Actor("player", "hall", (1, 0), [EthernetCable("spare")])
    actor.inventory.extend(Badge(str(level), level) for level in levels)
    door = Door("server-door", "hall", "servers", locked=True, required_badge_level=2)
    events = EventBus()
    received: list[PhysicalEvent] = []
    events.subscribe(received.append)

    assert actor.move_through(door, (4, 3), events) is granted
    expected = ("servers", (4, 3)) if granted else ("hall", (1, 0))
    assert (actor.room_id, actor.position) == expected
    assert received == [DoorAccessed(door.id, granted)]


def test_actor_cannot_use_a_door_in_another_room() -> None:
    actor = Actor("player", "lobby", (0, 0))
    door = Door("office-door", "hall", "office")
    events = EventBus()
    received: list[PhysicalEvent] = []
    events.subscribe(received.append)

    assert not actor.move_through(door, (5, 2), events)
    assert (actor.room_id, actor.position) == ("lobby", (0, 0))
    assert received == []
