from pathlib import Path

import pytest

from patchpanel.core.actor import Badge, RogueImplant
from patchpanel.core.cabling import EthernetCable, PortRef
from patchpanel.core.loader import SchemaError
from patchpanel.core.topology import load_world, save_world

pytestmark = pytest.mark.v1


def test_yaml_round_trip_restores_live_world_state(tmp_path: Path) -> None:
    source = tmp_path / "office.yaml"
    source.write_text(
        """\
rooms: [{id: office, name: Office}, {id: closet, name: Closet}]
doors: [{id: door, room_a_id: office, room_b_id: closet, locked: true}]
racks: [{id: rack, room_id: closet}]
wall_jacks: [{id: jack, room_id: office}]
panels: [{id: panel, rack_id: rack, wall_jack_by_front_port: {A: jack}}]
devices:
  - id: pc
    kind: workstation
    room_id: office
    interfaces: [{id: eth0, speed_mbps: 1000}]
  - id: switch
    kind: switch
    room_id: closet
    rack_id: rack
    interfaces: [{id: Gi1, speed_mbps: 1000}]
actors:
  - id: player
    room_id: office
    position: [1, 2]
    inventory:
      - {type: badge, id: pass, level: 1}
      - {type: cable, id: spare}
      - {type: implant, id: probe}
cables:
  - id: desk
    ports: [{owner_id: pc, port_id: eth0}, {owner_id: jack}]
  - id: patch
    ports: [{owner_id: panel, port_id: A}, {owner_id: switch, port_id: Gi1}]
  - id: loose
""",
        encoding="utf-8",
    )
    world = load_world(source)
    assert world.devices[0].interfaces[0].link_up
    actor = world.actors[0]
    assert actor.inventory == [Badge("pass", 1), EthernetCable("spare"), RogueImplant("probe")]
    assert actor.move_through(world.doors[0], (3, 4), world.cabling.events)
    world.cabling.set_wall_jack_admin_up("jack", False)
    world.cabling.unplug(EthernetCable("patch"), PortRef("switch", "Gi1"))

    saved = tmp_path / "saved.yaml"
    save_world(world, saved)
    restored = load_world(saved)
    assert restored == world
    assert restored.cabling.ports_for(EthernetCable("patch")) == (PortRef("panel", "A"),)
    assert not restored.devices[0].interfaces[0].link_up
    restored.cabling.plug(EthernetCable("patch"), PortRef("switch", "Gi1"))
    restored.cabling.set_wall_jack_admin_up("jack", True)
    assert restored.devices[0].interfaces[0].link_up


@pytest.mark.parametrize(
    "contents",
    [
        "rooms: [{id: a, name: A}, {id: a, name: B}]",
        "rooms: []\nracks: [{id: rack, room_id: missing}]",
        "rooms: []\ncables: [{id: cable, ports: [{owner_id: missing}]}]",
        "rooms: [{id: a, name: A}]\nwall_jacks: [{id: b, room_id: a, admin_up: 'false'}]",
        "rooms: []\nunknown: []",
    ],
)
def test_invalid_topology_reports_source_path(tmp_path: Path, contents: str) -> None:
    path = tmp_path / "invalid.yaml"
    path.write_text(contents, encoding="utf-8")
    with pytest.raises(SchemaError, match="invalid.yaml"):
        load_world(path)
