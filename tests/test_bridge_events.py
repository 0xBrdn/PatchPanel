import pytest

from patchpanel.bridge.events import EventForwarder, map_bus_event
from patchpanel.bridge.schema import Event as BridgeEvent
from patchpanel.bridge.validation import decode_server_message, encode_message
from patchpanel.core.events import (
    AlertRaised, BadgeScanned, CablePlugged, CableUnplugged, DoorAccessed,
    EventBus, FootstepEmitted, PortRef,
)
from patchpanel.core.spatial.grid import Surface
from patchpanel.core.spatial.noise import MovementMode


def test_map_bus_event_serializes_nested_port_refs_tuples_and_enums() -> None:
    events = [
        CablePlugged("lead", PortRef("sw1", "Gi0/1")),
        CableUnplugged("lead", PortRef("jack1")),
        BadgeScanned("d1", "b1", "c1", "lobby", 12, False, "expired"),
        AlertRaised("guard1", "footstep", "server_room", (4, 5), 20),
        FootstepEmitted("player", "office", (2, 3), 0.7, Surface.TILE, MovementMode.WALK),
    ]
    for seq, sim_event in enumerate(events):
        msg = map_bus_event(sim_event, seq=seq)
        assert isinstance(msg, BridgeEvent)
        assert msg.schema_version == 1
        assert msg.seq == seq
        assert msg.name == type(sim_event).__name__
        assert decode_server_message(encode_message(msg)) == msg

    plugged = map_bus_event(events[0], seq=0)
    assert plugged.fields == {
        "cable_id": "lead",
        "port": {"owner_id": "sw1", "port_id": "Gi0/1"},
    }
    alert = map_bus_event(events[3], seq=3)
    assert alert.fields == {
        "witness_id": "guard1",
        "trigger": "footstep",
        "room_id": "server_room",
        "position": [4, 5],
        "observed_tick": 20,
    }
    footstep = map_bus_event(events[4], seq=4)
    assert footstep.fields["surface"] == "tile"
    assert footstep.fields["mode"] == "walk"


def test_event_forwarder_push_pull_filtering_and_close() -> None:
    bus = EventBus()
    pushed: list[BridgeEvent] = []

    with EventForwarder(
        bus,
        pushed.append,
        event_types=(CablePlugged, BadgeScanned, AlertRaised),
    ) as forwarder:
        bus.publish(DoorAccessed("d1", True))  # Filtered out
        bus.publish(CablePlugged("c1", PortRef("sw1", "Gi0/1")))
        bus.publish(BadgeScanned("d1", "b1", None, "office", 5, True, "ok"))
        bus.publish(AlertRaised("g1", "noise", "hall", (1, 1), 8))

    # After context exit, further events are not forwarded.
    bus.publish(CablePlugged("c2", PortRef("sw1", "Gi0/2")))

    assert [(m.seq, m.name) for m in pushed] == [
        (0, "CablePlugged"),
        (1, "BadgeScanned"),
        (2, "AlertRaised"),
    ]
    assert forwarder.drain() == ()


def test_event_forwarder_buffers_when_no_callback_and_uses_shared_seq() -> None:
    bus = EventBus()
    counter = iter(range(10, 20))
    forwarder = EventForwarder(bus, seq_source=lambda: next(counter))

    bus.publish(CablePlugged("c1", PortRef("jack1")))
    bus.publish(AlertRaised("g1", "camera", "vault", (0, 0), 1))

    drained = forwarder.drain()
    assert [(m.seq, m.name) for m in drained] == [(10, "CablePlugged"), (11, "AlertRaised")]
    assert forwarder.drain() == ()
    forwarder.close()

    with pytest.raises(ValueError, match="nonnegative"):
        map_bus_event(DoorAccessed("d1", True), seq=-1)
    with pytest.raises(TypeError, match="Event subclass"):
        EventForwarder(bus, event_types=(int,))  # type: ignore[arg-type]
