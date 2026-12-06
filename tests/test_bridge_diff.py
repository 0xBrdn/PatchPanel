import pytest

from patchpanel.bridge.diff import DIFF_HZ, DIFF_INTERVAL_SECONDS, DiffEngine, compute_diff
from patchpanel.bridge.schema import EntityRef
from patchpanel.bridge.snapshot import build_snapshot
from patchpanel.bridge.validation import decode_server_message, encode_message
from patchpanel.core.actor import Actor
from patchpanel.core.cabling import EthernetCable, PortRef
from patchpanel.core.topology import World
from patchpanel.core.world import NetworkInterface, PhysicalDevice, Room


def _make_world() -> World:
    return World(
        rooms=[Room("office", "Office")],
        devices=[
            PhysicalDevice(
                "sw1",
                "switch",
                "office",
                interfaces=[
                    NetworkInterface("Gi0/1", 1000),
                    NetworkInterface("Gi0/2", 1000),
                ],
            )
        ],
        actors=[Actor("player", "office", (0, 0))],
        cables=[EthernetCable("c1")],
    )


def test_diff_engine_paces_at_30_hz_and_emits_only_changed_entities() -> None:
    now = 10.0
    world = _make_world()
    engine = DiffEngine(clock=lambda: now)

    snapshot = engine.begin(world)
    assert snapshot.seq == 0
    assert engine.seq == 1

    # Move actor before 1/30s has elapsed: paced out.
    world.actors[0].position = (1, 0)
    now += DIFF_INTERVAL_SECONDS * 0.5
    assert engine.tick(world) is None
    assert engine.seq == 1

    # Once 1/30s elapses, emit Diff containing only the changed actor.
    now += DIFF_INTERVAL_SECONDS * 0.6
    diff1 = engine.tick(world)
    assert diff1 is not None
    assert diff1.seq == 1
    assert diff1.removed == ()
    assert [(e.kind, e.id) for e in diff1.changed] == [("actor", "player")]
    assert diff1.changed[0].fields["position"] == [1, 0]
    assert decode_server_message(encode_message(diff1)) == diff1

    # No changes after interval -> None, seq stays monotonic without gaps.
    now += DIFF_INTERVAL_SECONDS
    assert engine.tick(world) is None
    assert engine.seq == 2

    # Plugging a cable updates only the port and cable entities; removing an actor populates removed.
    world.cabling.plug(world.cables[0], PortRef("sw1", "Gi0/1"))
    world.actors.pop()
    now += DIFF_INTERVAL_SECONDS
    diff2 = engine.tick(world)
    assert diff2 is not None
    assert diff2.seq == 2
    assert {(e.kind, e.id) for e in diff2.changed} == {("port", "sw1:Gi0/1"), ("cable", "c1")}
    assert diff2.removed == (EntityRef("actor", "player"),)


def test_diff_engine_validation_and_compute_diff() -> None:
    assert DIFF_HZ == 30
    with pytest.raises(ValueError, match="positive"):
        DiffEngine(hz=0)

    world = _make_world()
    engine = DiffEngine()
    with pytest.raises(RuntimeError, match="begin"):
        engine.tick(world)

    s0 = build_snapshot(world, seq=0)
    world.actors[0].position = (2, 3)
    s1 = build_snapshot(world, seq=1)
    diff = compute_diff(s0, s1, seq=5)
    assert diff.seq == 5
    assert [(e.kind, e.id) for e in diff.changed] == [("actor", "player")]
    assert diff.removed == ()
