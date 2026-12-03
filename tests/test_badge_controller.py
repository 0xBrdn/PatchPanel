import pytest

from patchpanel.core.actor import Actor, Badge
from patchpanel.core.clock import SimClock
from patchpanel.core.events import BadgeScanned, DoorAccessed, EventBus
from patchpanel.core.security.badges import CredentialRegistry, DoorController, FailureMode
from patchpanel.core.world import Door, NetworkInterface


def test_badges_and_clones_share_revocation_and_direction_history() -> None:
    registry = CredentialRegistry()
    staff = Badge("staff", 2)
    registry.register(staff)
    clone = registry.clone("staff", "copy")
    door = Door("gate", "hall", "lab", True, 2)
    clock, events = SimClock(), EventBus()
    controller = DoorController(door, registry, clock)
    scans: list[BadgeScanned] = []
    attempts: list[DoorAccessed] = []
    events.subscribe(BadgeScanned, scans.append)
    events.subscribe(DoorAccessed, attempts.append)
    lee = Actor("lee", "hall", (0, 0), [staff])
    kim = Actor("kim", "hall", (0, 0), [clone])
    assert lee.move_through(door, (1, 0), events)
    clock.advance()
    assert not kim.move_through(door, (1, 0), events)
    assert kim.room_id == "hall"
    assert scans[-1] == BadgeScanned("gate", "copy", "staff", "hall", 1, False, "Anti-passback")
    assert lee.move_through(door, (0, 0), events)
    assert kim.move_through(door, (1, 0), events)
    registry.revoke("copy")
    assert not lee.move_through(door, (1, 0), events)
    assert scans[-1].reason == "Credential revoked"
    assert scans == controller.access_log
    assert [entry.granted for entry in scans] == [entry.granted for entry in attempts]


@pytest.mark.parametrize(("mode", "allowed"), [(FailureMode.FAIL_OPEN, True), (FailureMode.FAIL_SECURE, False)])
def test_network_outage_uses_configured_policy(mode: FailureMode, allowed: bool) -> None:
    door = Door("gate", "hall", "lab", True)
    interface = NetworkInterface("eth0", 100)
    controller = DoorController(door, CredentialRegistry(), SimClock(), failure_mode=mode, interface=interface)
    events = EventBus()
    actor = Actor("lee", "hall", (0, 0))
    assert actor.move_through(door, (1, 0), events) is allowed
    assert controller.access_log[-1].reason == mode.value
    interface.link_up = True
    assert not actor.move_through(door, (0, 0), events)
    assert controller.access_log[-1].reason == "Unknown or missing badge"


def test_registry_level_controls_access_even_when_inventory_claims_more() -> None:
    registry = CredentialRegistry()
    registry.register(Badge("guest", 1))
    door = Door("gate", "hall", "lab", True, 2)
    controller = DoorController(door, registry, SimClock())
    actor = Actor("kim", "hall", (0, 0), [Badge("guest", 4)])
    assert not actor.move_through(door, (1, 0), EventBus())
    assert controller.access_log[-1].reason == "Insufficient badge level"


def test_stair_gate_checks_registry_before_scheduling_travel() -> None:
    from patchpanel.core.floors import Building, Campus, Floor, FloorPosition, Stairs

    clock, events = SimClock(), EventBus()
    gate = Door("gate", "hall", "lab", True)
    stairs = Stairs("stairs", FloorPosition("west", 0, 0, 0), FloorPosition("west", 1, 0, 0), 1, door=gate)
    campus = Campus((Building("west", (Floor(0, ("hall",)), Floor(1, ("lab",)))),), (stairs,))
    registry = CredentialRegistry()
    controller = DoorController(gate, registry, clock)
    badge = Badge("staff", 2)
    actor = Actor("lee", "hall", (0, 0), [badge])
    assert not campus.use_stairs(actor, stairs, clock, events)
    registry.register(badge)
    assert campus.use_stairs(actor, stairs, clock, events)
    clock.advance()
    assert actor.room_id == "lab"
    assert [entry.granted for entry in controller.access_log] == [False, True]
