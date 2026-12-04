from patchpanel.core.clock import SimClock
from patchpanel.core.events import AlertRaised, EventBus, FootstepEmitted
from patchpanel.core.npc import BadgeDoorCrossed, BehaviorState, NPC, Role
from patchpanel.core.spatial.grid import Surface
from patchpanel.core.spatial.noise import MovementMode
from patchpanel.ui.render.actor_animation import ActorAnimations


def test_footsteps_select_alternating_contact_frames_and_badge_gesture_expires() -> None:
    clock, events = SimClock(0.1), EventBus()
    animations = ActorAnimations(clock, events)
    npc = NPC(id="guard", room_id="office", position=(2, 1), role=Role.SECURITY_GUARD)
    assert animations.npc_frame(npc) == ("security_guard_idle_south_0", "")
    for x, contact in [(3, 0), (4, 2)]:
        npc.position = (x, 1)
        events.publish(FootstepEmitted(npc.id, "office", npc.position, 0.1, Surface.TILE, MovementMode.SNEAK))
        assert animations.npc_frame(npc) == (f"security_guard_sneak_east_{contact}", "")
        clock.advance()
    events.publish(BadgeDoorCrossed(npc.id, npc.role, "door", "office", "hall", npc.position, (5, 1)))
    assert animations.npc_frame(npc)[0] == "security_guard_badge_swipe_east_0"
    for _ in range(7):
        clock.advance()
    assert animations.npc_frame(npc)[0] == "security_guard_idle_east_0"


def test_radio_bubble_temporarily_overrides_behavior_and_stays_with_witness() -> None:
    clock, events = SimClock(0.5), EventBus()
    animations = ActorAnimations(clock, events)
    npc = NPC(id="witness", room_id="hall", position=(1, 1), role=Role.EMPLOYEE)
    for state, action, bubble in [
        (BehaviorState.WORKING, "typing", ""), (BehaviorState.ON_BREAK, "idle", "coffee"),
        (BehaviorState.INVESTIGATING, "idle", "?"), (BehaviorState.CHASING, "run", "!"),
    ]:
        npc.state = state
        assert animations.npc_frame(npc) == (f"employee_{action}_south_0", bubble)
    events.publish(AlertRaised(npc.id, "noise", "hall", npc.position, 0))
    assert animations.npc_frame(npc)[1] == "phone"
    assert animations.frame("player", "body", (0, 0), "idle")[1] == ""
    for _ in range(3):
        clock.advance()
    assert animations.npc_frame(npc)[1] == "!"
    animations.close()
    events.publish(AlertRaised(npc.id, "noise", "hall", npc.position, 3))
    assert animations.npc_frame(npc)[1] == "!"
