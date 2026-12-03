import pytest

from patchpanel.core.cabling import Cabling, EthernetCable, PortRef
from patchpanel.core.events import (
    CablePlugged,
    CableUnplugged,
    DoorAccessed,
    EventBus,
    LinkStateChanged,
    PhysicalEvent,
)
from patchpanel.core.world import Door, NetworkInterface, PhysicalDevice

pytestmark = pytest.mark.v1


def test_door_attempts_notify_all_subscribers() -> None:
    events = EventBus()
    first: list[PhysicalEvent] = []
    second: list[PhysicalEvent] = []
    events.subscribe(first.append)
    events.subscribe(second.append)
    door = Door("closet", "hall", "rack-room", locked=True)

    assert not door.attempt_access(events)
    assert door.attempt_access(events, badge_level=1)
    assert first == second == [DoorAccessed("closet", False), DoorAccessed("closet", True)]


def test_cable_events_precede_the_resulting_link_changes() -> None:
    events = EventBus()
    received: list[PhysicalEvent] = []
    events.subscribe(received.append)
    devices = [
        PhysicalDevice(name, "server", "office", interfaces=[NetworkInterface("eth0", 1000)])
        for name in ("left", "right")
    ]
    wiring = Cabling(devices=devices, events=events)
    cable = EthernetCable("patch")
    left, right = PortRef("left", "eth0"), PortRef("right", "eth0")
    wiring.plug(cable, left)
    with pytest.raises(ValueError, match="occupied"):
        wiring.plug(cable, left)
    wiring.plug(cable, right)
    wiring.unplug(cable, left)
    with pytest.raises(ValueError, match="not plugged"):
        wiring.unplug(cable, left)

    assert received == [
        CablePlugged("patch", left),
        CablePlugged("patch", right),
        LinkStateChanged(left, True),
        LinkStateChanged(right, True),
        CableUnplugged("patch", left),
        LinkStateChanged(left, False),
        LinkStateChanged(right, False),
    ]
