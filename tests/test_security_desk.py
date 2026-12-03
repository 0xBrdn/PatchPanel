import pytest

from patchpanel.core.detection.guards import GuardResponse
from patchpanel.core.events import AlertRaised
from patchpanel.core.floors import FloorPosition
from patchpanel.core.npc import NPC, BehaviorState, Role
from patchpanel.core.security.camera import Camera, CameraState
from patchpanel.core.security.desk import SecurityDesk
from patchpanel.core.topology import World
from patchpanel.core.world import Room


def test_wall_selection_tracks_live_camera_state() -> None:
    world = World([Room("desk", "Desk")])
    place = FloorPosition("main", 0, 0, 0)
    cameras = [Camera(name, place, 0, 90, 8) for name in ("west", "east")]
    desk = SecurityDesk(world, "desk", (1, 0), cameras, staffed_ticks=1, unstaffed_ticks=3)
    assert desk.selected_feed is cameras[0]
    desk.select_feed("east")
    cameras[1].set_state(CameraState.OFFLINE, world.cabling.events)
    assert desk.selected_feed.state is CameraState.OFFLINE
    with pytest.raises(KeyError):
        desk.select_feed("missing")
    assert desk.selected_feed is cameras[1]


def test_staffing_at_alert_time_controls_guard_response() -> None:
    monitor = NPC("lee", "desk", (1, 0), role=Role.SECURITY_GUARD)
    responder = NPC("kim", "hall", (0, 0), role=Role.SECURITY_GUARD)
    clerk = NPC("max", "desk", (1, 0), role=Role.EMPLOYEE)
    world = World([Room("desk", "Desk"), Room("hall", "Hall")], actors=[monitor, responder, clerk])
    desk = SecurityDesk(world, "desk", (1, 0), (), staffed_ticks=1, unstaffed_ticks=3)
    events = world.cabling.events
    GuardResponse(responder, events, desk=desk)
    monitor.in_transit = True
    assert not desk.staffed
    events.publish(AlertRaised("max", "noise", "hall", (2, 0), 0))
    monitor.in_transit = False
    assert desk.staffed
    world.clock.advance()
    world.clock.advance()
    assert responder.state is BehaviorState.IDLE
    world.clock.advance()
    assert responder.state is BehaviorState.INVESTIGATING
    responder.transition_to(BehaviorState.IDLE)
    events.publish(AlertRaised("max", "noise", "hall", (3, 0), 3))
    monitor.position = (2, 0)
    assert not desk.staffed
    world.clock.advance()
    assert responder.state is BehaviorState.INVESTIGATING
