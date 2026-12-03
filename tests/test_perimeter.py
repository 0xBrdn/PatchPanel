import pytest

from patchpanel.core.actor import Actor, Badge
from patchpanel.core.events import DoorAccessed, EventBus
from patchpanel.core.floors import Building, Floor
from patchpanel.core.perimeter import Fence, OutdoorZone, ZoneKind
from patchpanel.core.world import Door


def test_building_perimeter_supports_fences_and_badge_gates() -> None:
    gate = Door("entrance", "lobby", "lot", locked=True, required_badge_level=2)
    building = Building(
        "west", (Floor(0, ("lot", "lobby", "dock")),),
        outdoor_zones=(OutdoorZone("lot", ZoneKind.PARKING), OutdoorZone("lobby", ZoneKind.LOBBY),
                       OutdoorZone("dock", ZoneKind.LOADING_DOCK)),
        fences=(Fence("lot", "dock"), Fence("lot", "lobby", gate)),
    )
    fence, entrance = building.fences
    actor = Actor("player", "lot", (1, 0))
    events = EventBus()
    attempts: list[DoorAccessed] = []
    events.subscribe(DoorAccessed, attempts.append)
    assert not fence.cross(actor, (2, 0), events)
    assert not entrance.cross(actor, (2, 0), events)
    assert (actor.room_id, actor.position) == ("lot", (1, 0))
    actor.inventory.append(Badge("staff", 2))
    assert entrance.cross(actor, (2, 0), events)
    assert (actor.room_id, actor.position) == ("lobby", (2, 0))
    gate.locked = False
    actor.inventory.clear()
    assert entrance.cross(actor, (1, 0), events)
    assert actor.room_id == "lot"
    assert attempts == [DoorAccessed("entrance", granted) for granted in (False, True, True)]


def test_gate_must_match_fence_endpoints() -> None:
    with pytest.raises(ValueError, match="gate must connect"):
        Fence("lot", "lobby", Door("gate", "lot", "dock"))


def test_perimeter_references_must_belong_to_building() -> None:
    floors = (Floor(0, ("lot", "office", "lab")),)
    lot = OutdoorZone("lot", ZoneKind.PARKING)
    with pytest.raises(ValueError, match="Outdoor zones"):
        Building("west", floors, (OutdoorZone("unknown", ZoneKind.LOBBY),))
    for fence in (Fence("lot", "unknown"), Fence("office", "lab")):
        with pytest.raises(ValueError, match="border an outdoor zone"):
            Building("west", floors, (lot,), (fence,))
    with pytest.raises(ValueError, match="Duplicate perimeter fence"):
        Building("west", floors, (lot,), (Fence("lot", "lab"), Fence("lab", "lot")))
