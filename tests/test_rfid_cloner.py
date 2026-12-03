from pathlib import Path

from patchpanel.core.actor import Actor, Badge
from patchpanel.core.gadgets import BlankCard
from patchpanel.core.gadgets.cloner import RFIDCloner
from patchpanel.core.npc import NPC, Role
from patchpanel.core.security.badges import CredentialRegistry
from patchpanel.core.topology import World, load_world, save_world
from patchpanel.core.world import Room


def test_dwell_storage_and_blank_card_follow_inventory_and_registry(tmp_path: Path) -> None:
    badge = Badge("staff", 2)
    registry = CredentialRegistry()
    registry.register(badge)
    cloner = RFIDCloner("unit", uses=1, radius_tiles=1, dwell_ticks=2)
    blank = BlankCard("spare")
    holder = Actor("player", "hall", (0, 0), [cloner, blank])
    target = NPC("lee", "hall", (1, 0), [badge], role=Role.EMPLOYEE)
    world = World([Room("hall", "Hall")], actors=[holder, target])
    assert cloner.start(world, holder, target, badge.id, registry)
    world.clock.advance()
    assert not cloner.write_card(holder, blank, registry)
    target.position = (2, 0)
    world.clock.advance()
    target.position = (1, 0)
    world.clock.advance()
    assert holder.inventory[0] is cloner
    assert cloner.start(world, holder, target, badge.id, registry)
    world.clock.advance()
    world.clock.advance()
    loaded = holder.inventory[0]
    assert isinstance(loaded, RFIDCloner)
    assert (loaded.credential_id, loaded.uses) == ("staff", 0)
    path = tmp_path / "office.yaml"
    save_world(world, path)
    assert load_world(path).actors == world.actors
    assert not loaded.write_card(holder, BlankCard("spare"), registry)
    assert loaded.write_card(holder, blank, registry)
    assert holder.inventory[1] == Badge("spare", 2)
    assert not loaded.write_card(holder, blank, registry)
    assert registry.lookup("spare") == badge
    registry.revoke("staff")
    assert registry.is_revoked(holder.inventory[1])
