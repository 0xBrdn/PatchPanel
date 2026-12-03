from pathlib import Path

import pytest

from patchpanel.core.actor import Badge
from patchpanel.core.npc import NPC, Clothing, Role
from patchpanel.core.topology import World, load_world, save_world
from patchpanel.core.world import Room


@pytest.mark.parametrize("role", list(Role))
def test_role_and_clothing_do_not_grant_badge_access(role: Role) -> None:
    npc = NPC("lee", "lobby", (0, 0), role=role, clothing=Clothing(visitor_badge=True, uniform=True))
    assert npc.badge_level is None
    npc.inventory.extend([Badge("guest", 0), Badge("staff", 2)])
    assert npc.badge_level == 2
    npc.inventory.pop()
    assert npc.badge_level == 0


def test_world_restores_npc_role_clothing_and_credentials(tmp_path: Path) -> None:
    npc = NPC("lee", "lobby", (1, 2), [Badge("staff", 2)], role=Role.IT_TECHNICIAN,
              clothing=Clothing(it_vest=True, uniform=True))
    world = World([Room("lobby", "Lobby")], actors=[npc])
    path = tmp_path / "office.yaml"
    save_world(world, path)
    assert load_world(path).actors == [npc]
