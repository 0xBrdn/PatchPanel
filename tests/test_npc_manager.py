from pathlib import Path

import pytest

from patchpanel.core.actor import Actor
from patchpanel.core.loader import SchemaError
from patchpanel.core.npc import NPC, Role
from patchpanel.core.npc.manager import NPCManager
from patchpanel.core.topology import World, configure_npc_population
from patchpanel.core.world import Room


def test_cap_counts_existing_npcs_and_despawn_frees_capacity() -> None:
    player = Actor("player", "hall", (0, 0))
    guard = NPC("lee", "hall", (1, 0), role=Role.SECURITY_GUARD)
    world = World([Room("hall", "Hall")], actors=[player, guard])
    manager = NPCManager(world, 1)
    visitor = NPC("kim", "hall", (2, 0), role=Role.VISITOR)
    with pytest.raises(ValueError, match="cap"):
        manager.spawn([visitor])
    assert not manager.despawn("player")
    assert manager.despawn("lee")
    manager.spawn([visitor])
    assert world.actors == [player, visitor]
    assert manager.population == 1


@pytest.mark.parametrize("override", [
    {"id": "lee"}, {"id": "player"}, {"room_id": "missing"}, {"role": "unknown"}, {"role": None},
])
def test_invalid_scenario_batch_preserves_world(override: dict[str, object]) -> None:
    player = Actor("player", "hall", (0, 0))
    world = World([Room("hall", "Hall")], actors=[player])
    first = {"id": "lee", "room_id": "hall", "position": [1, 0], "role": "cleaner"}
    second = first | {"id": "kim"} | override
    with pytest.raises(SchemaError, match="office.yaml"):
        configure_npc_population(world, {"npcs": [first, second]}, Path("office.yaml"))
    assert world.actors == [player]
    assert world.npc_manager is None


def test_scenario_start_spawns_configured_npc(tmp_path: Path) -> None:
    pytest.importorskip("pygame")
    from patchpanel.ui.menu import Scenario

    path = tmp_path / "office.yaml"
    path.write_text("""\
duration_ms: 10000
objectives: [{id: link, type: link_state, device: desk-pc, port: eth0, up: true}]
npc_population_cap: 1
npcs:
  - id: lee
    role: it_technician
    room_id: office
    position: [5, 6]
    clothing: {it_vest: true}
    inventory: [{type: badge, id: staff, level: 2}]
""", encoding="utf-8")
    layout, _ = Scenario("Office", path).start("Blue")
    npc, = [actor for actor in layout.world.actors if isinstance(actor, NPC)]
    assert (npc.id, npc.role, npc.position) == ("lee", Role.IT_TECHNICIAN, (5, 6))
    assert npc.clothing.it_vest and npc.badge_level == 2
    assert layout.world.npc_manager.population_cap == 1
