import pytest

from patchpanel.core.actor import Actor
from patchpanel.core.detection.guards import GuardResponse, IDChallenge
from patchpanel.core.detection.incidents import GuardAction, GuardActivity, PhysicalIncident
from patchpanel.core.detection.radio import WitnessRadio
from patchpanel.core.events import AlertRaised
from patchpanel.core.npc import NPC, Clothing, Role
from patchpanel.core.topology import World
from patchpanel.core.world import Room


def test_feed_correlates_radio_reports_with_guard_actions() -> None:
    world = World([Room("lab", "Lab")])
    events = world.cabling.events
    live: list[PhysicalIncident] = []
    events.subscribe(PhysicalIncident, live.append)
    witness = NPC("lee", "lab", (1, 0), role=Role.EMPLOYEE)
    guard = NPC("kim", "lab", (0, 0), role=Role.SECURITY_GUARD)
    response = GuardResponse(guard, events)
    radio = WitnessRadio(world.clock, events, delay_ticks=2)
    witness.suspicion.accumulate(80)
    assert radio.report(witness, "noise")
    world.clock.advance()
    assert not live
    world.clock.advance()
    world.clock.advance()
    subject = Actor("player", "lab", (1, 0))
    assert not response.challenge(subject, IDChallenge(Clothing(), "task-a"), Clothing(), "task-b")
    report = AlertRaised("lee", "noise", "lab", (1, 0), 0)
    assert live == world.incidents.entries == [
        PhysicalIncident(2, report),
        PhysicalIncident(2, GuardActivity(GuardAction.INVESTIGATING, "kim", "lab", (1, 0), None, report)),
        PhysicalIncident(3, GuardActivity(GuardAction.PURSUING, "kim", "lab", (1, 0), "player", report)),
    ]


def test_blue_panel_shows_incidents_logged_before_and_after_opening() -> None:
    pygame = pytest.importorskip("pygame")
    from patchpanel.ui.room_map import example_map
    from patchpanel.ui.security_panel import SecurityPanel

    layout = example_map()
    events = layout.world.cabling.events
    events.publish(AlertRaised("lee", "noise", "office", (1, 0), 0))
    panel = SecurityPanel(layout)
    for _ in range(2):
        panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB))
    layout.world.clock.advance()
    events.publish(GuardActivity(GuardAction.CLEARED, "kim", "office", (2, 0), "guest", None))
    latest, earlier = panel.rows()
    assert "Tick 1" in latest and "ID check passed" in latest and "guest" in latest
    assert "Tick 0" in earlier and "Radio   lee   noise" in earlier
