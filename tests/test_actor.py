import pytest

from patchpanel.core.actor import Actor, Badge, RogueImplant
from patchpanel.core.cabling import EthernetCable

pytestmark = pytest.mark.v1


def test_actors_carry_items_independently() -> None:
    player = Actor("player", "office", (3, 5))
    guard = Actor("guard", "hall", (1, 2))
    items = [Badge("visitor", 0), EthernetCable("spare"), RogueImplant("implant")]
    player.inventory.extend(items)

    assert player.room_id == "office"
    assert player.position == (3, 5)
    assert player.inventory == items
    assert guard.inventory == []


def test_badge_rejects_negative_level() -> None:
    with pytest.raises(ValueError, match="nonnegative"):
        Badge("invalid", -1)
