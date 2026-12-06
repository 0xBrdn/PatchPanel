import pytest

from patchpanel.bridge.snapshot import build_snapshot
from patchpanel.bridge.validation import decode_server_message, encode_message
from patchpanel.core.actor import Actor
from patchpanel.core.cabling import EthernetCable, PortRef
from patchpanel.core.floors import Building, Campus, Floor
from patchpanel.core.npc import BehaviorState, NPC, Role
from patchpanel.core.spatial.lighting import LightSource, RoomLighting
from patchpanel.core.spatial.noise import MovementMode
from patchpanel.core.topology import World
from patchpanel.core.world import Door, NetworkInterface, PatchPanel, PhysicalDevice, Rack, Room, WallJack


def _make_world() -> World:
    rooms = [
        Room("server_room", "Server Room", RoomLighting(0.2, (LightSource((2, 3), 4.0, 0.8),))),
        Room("office", "Office"),
    ]
    doors = [Door("d1", "office", "server_room", locked=True, required_badge_level=2)]
    racks = [Rack("rack1", "server_room")]
    wall_jacks = [WallJack("jack1", "office")]
    panels = [PatchPanel("pp1", "rack1", {"p1": "jack1"})]
    devices = [
        PhysicalDevice(
            "sw1",
            "switch",
            "server_room",
            rack_id="rack1",
            interfaces=[NetworkInterface("Gi0/1", 1000, "aa:bb:cc:dd:ee:01")],
        ),
        PhysicalDevice(
            "pc1",
            "workstation",
            "office",
            interfaces=[NetworkInterface("eth0", 1000, "aa:bb:cc:dd:ee:02")],
            monitor_on=False,
            screen_locked=True,
        ),
    ]
    cables = [EthernetCable("c_patch"), EthernetCable("c_drop"), EthernetCable("c_spare")]
    actors = [
        Actor("player", "office", (1, 2), movement_mode=MovementMode.SNEAK),
        NPC("guard", "server_room", (3, 1), role=Role.SECURITY_GUARD, state=BehaviorState.PATROLLING),
    ]
    campus = Campus((Building("hq", (Floor(0, ("office",)), Floor(1, ("server_room",)))),))
    world = World(
        rooms=rooms,
        doors=doors,
        racks=racks,
        wall_jacks=wall_jacks,
        panels=panels,
        devices=devices,
        actors=actors,
        cables=cables,
        campus=campus,
    )
    world.cabling.plug(cables[0], PortRef("sw1", "Gi0/1"))
    world.cabling.plug(cables[0], PortRef("pp1", "p1"))
    world.cabling.plug(cables[1], PortRef("jack1"))
    world.cabling.plug(cables[1], PortRef("pc1", "eth0"))
    return world


def test_build_snapshot_covers_all_entity_kinds_and_round_trips() -> None:
    world = _make_world()
    snapshot = build_snapshot(world, seq=4)

    assert snapshot.schema_version == 1
    assert snapshot.seq == 4
    assert decode_server_message(encode_message(snapshot)) == snapshot

    by_key = {(entity.kind, entity.id): entity.fields for entity in snapshot.entities}
    assert by_key[("room", "server_room")] == {
        "name": "Server Room",
        "building_id": "hq",
        "floor": 1,
        "ambient_light": 0.2,
        "light_sources": [{"position": [2, 3], "radius_tiles": 4.0, "intensity": 0.8}],
    }
    assert by_key[("door", "d1")] == {
        "room_a_id": "office",
        "room_b_id": "server_room",
        "locked": True,
        "required_badge_level": 2,
    }
    assert by_key[("device", "pc1")] == {
        "device_kind": "workstation",
        "room_id": "office",
        "rack_id": None,
        "monitor_on": False,
        "screen_locked": True,
    }
    assert by_key[("port", "sw1:Gi0/1")]["link_up"] is True
    assert by_key[("port", "sw1:Gi0/1")]["cable_id"] == "c_patch"
    assert by_key[("port", "jack1")]["port_kind"] == "wall_jack"
    assert by_key[("port", "pp1:p1")]["wall_jack_id"] == "jack1"
    assert by_key[("cable", "c_patch")] == {
        "endpoints": [
            {"owner_id": "sw1", "port_id": "Gi0/1"},
            {"owner_id": "pp1", "port_id": "p1"},
        ]
    }
    assert by_key[("cable", "c_spare")] == {"endpoints": []}
    assert by_key[("actor", "player")] == {
        "room_id": "office",
        "position": [1, 2],
        "movement_mode": "sneak",
        "in_transit": False,
        "is_npc": False,
    }
    assert by_key[("actor", "guard")] == {
        "room_id": "server_room",
        "position": [3, 1],
        "movement_mode": "walk",
        "in_transit": False,
        "is_npc": True,
        "role": "security_guard",
        "state": "patrolling",
    }


def test_build_snapshot_is_deterministic_and_validates_seq() -> None:
    world_a = _make_world()
    world_b = _make_world()
    world_b.rooms.reverse()
    world_b.devices.reverse()
    world_b.actors.reverse()
    world_b.cables.reverse()

    assert build_snapshot(world_a, seq=0) == build_snapshot(world_b, seq=0)
    with pytest.raises(ValueError, match="nonnegative"):
        build_snapshot(world_a, seq=-1)
