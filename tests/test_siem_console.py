import pygame

from patchpanel.core.events import BadgeScanned
from patchpanel.core.gadgets.workstation import USBInserted
from patchpanel.siem.triage import IncidentTriage
from patchpanel.ui.room_map import example_map
from patchpanel.ui.siem_console import SiemConsole


def press(console: SiemConsole, key: int) -> None:
    console.handle(pygame.event.Event(pygame.KEYDOWN, key=key))


def test_live_queue_timeline_incident_and_query() -> None:
    layout = example_map()
    bus = layout.world.cabling.events
    console = SiemConsole(layout, IncidentTriage(bus))
    bus.publish(BadgeScanned("reader", None, None, "desk", 0, False, "Denied"))
    bus.publish(USBInserted("desk", "device", "port", 0))
    console.update()
    assert len(console.rows()) == 2
    press(console, pygame.K_TAB)
    press(console, pygame.K_TAB)
    assert console.rows() == ["MEDIUM   desk   2 alerts"]
    press(console, pygame.K_f)
    assert console.triage.false_positives == 1
    press(console, pygame.K_SLASH)
    console.draft = "source =="
    press(console, pygame.K_RETURN)
    assert console.editing and console.message
    console.draft = 'source == "edr"'
    press(console, pygame.K_RETURN)
    assert len(console.rows()) == 1 and "usb_inserted" in console.rows()[0]
    console.close()
    bus.publish(USBInserted("other", "device", "port", 1))
    assert len(console.store) == 2


def test_response_locks_selected_door_and_can_be_undone() -> None:
    layout = example_map()
    door = layout.world.doors[0]
    door.locked = False
    bus = layout.world.cabling.events
    console = SiemConsole(layout, IncidentTriage(bus))
    bus.publish(BadgeScanned(door.id, None, None, "office", 0, False, "Denied"))
    console.update()
    press(console, pygame.K_r)
    assert door.locked
    press(console, pygame.K_u)
    assert not door.locked
