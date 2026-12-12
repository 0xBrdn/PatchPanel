"""Travel through the same simulation used by the Godot office cutaway."""
from pathlib import Path

import pytest

from patchpanel.bridge.gameplay import Gameplay
from patchpanel.bridge.schema import Command, GameAction, MoveIntent
from patchpanel.bridge.session import BridgeSession
from patchpanel.core.cabling import EthernetCable, PortRef
from patchpanel.core.floors import Campus
from patchpanel.core.sandbox import Sandbox
from patchpanel.core.topology import World

OFFICE = Path(__file__).resolve().parents[1] / "scenarios/sandbox/office.yaml"


def test_lift_requires_proximity_and_safe_arrival(tmp_path: Path) -> None:
    game = Gameplay(OFFICE, sandbox=True, save_dir=tmp_path)
    session = BridgeSession(game.world, gameplay=game)
    actor = game.world.actors[0]
    office = next(e for e in session._snapshot(0).entities if e.kind == "room" and e.id == "office")
    assert office.fields["lift"]["seconds_per_floor"] == pytest.approx(.7)
    assert office.fields["lift"]["door_seconds"] == pytest.approx(.3)
    with pytest.raises(ValueError, match="closer"):
        game.game_action(GameAction("take_lift", "plant"))
    actor.position = (11, 6)
    with pytest.raises(ValueError, match="Unknown"):
        game.game_action(GameAction("take_lift", "closet"))
    cable = next(c for c in actor.inventory if isinstance(c, EthernetCable))
    port = PortRef("desk-pc", "eth0")
    game.world.cabling.plug(cable, port)
    with pytest.raises(ValueError, match="loose lead"):
        game.game_action(GameAction("take_lift", "plant"))
    game.world.cabling.unplug(cable, port)
    game.game_action(GameAction("take_lift", "plant"))
    session.handle_command(Command(1, 0, MoveIntent((1., 0.))))
    assert actor.in_transit and actor.position == (11, 5)
    with pytest.raises(ValueError, match="arrives"):
        game.game_action(GameAction("save_sandbox", "slot1"))
    game.advance(1.2)
    assert actor.room_id == "plant" and not actor.in_transit
    assert game.grids["plant"].tile_at(6, 11).blocks_movement
    assert not game.grids["office"].tile_at(6, 11).blocks_movement
    game.game_action(GameAction("save_sandbox", "slot1"))
    restored = Gameplay(OFFICE, sandbox=True, save_dir=tmp_path, slot="slot1")
    assert restored.world.actors[0].room_id == "plant"
    restored.game_action(GameAction("take_lift", "gallery"))
    restored.advance(2)
    assert restored.world.actors[0].room_id == "gallery"


def test_old_office_slot_keeps_links_and_inventory(tmp_path: Path) -> None:
    template = Gameplay(OFFICE, sandbox=True).world
    rooms = ("office", "closet")
    old = World([r for r in template.rooms if r.id in rooms], template.doors,
                [r for r in template.racks if r.room_id in rooms], template.wall_jacks, template.panels,
                [d for d in template.devices if d.room_id in rooms], actors=template.actors,
                campus=Campus.single_floor(rooms))
    cable = next(c for c in old.actors[0].inventory if isinstance(c, EthernetCable))
    old.cabling.plug(cable, PortRef("desk-pc", "eth0"))
    old.actors[0].position = (9, 9)
    slot = tmp_path / "auto.json"
    Sandbox(old).save(slot)
    original = slot.read_bytes()
    restored = Gameplay(OFFICE, sandbox=True, save_dir=tmp_path)
    assert restored.world.campus.elevators and restored.world.actors[0].position == (9, 9)
    assert restored.world.cabling.cable_at(PortRef("desk-pc", "eth0")) == cable
    assert restored.world.cabling.cable_at(PortRef("OPS-01", "Gi0/2")).id == "weather-feed"
    assert slot.read_bytes() == original
