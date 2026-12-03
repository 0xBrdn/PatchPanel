from pathlib import Path

import pytest

from patchpanel.core.actor import Actor, RogueImplant
from patchpanel.core.events import EventBus, GadgetUsed
from patchpanel.core.gadgets import Gadget
from patchpanel.core.topology import World, load_world, save_world
from patchpanel.core.world import Room


@pytest.mark.parametrize(("uses", "battery"), [(1, 3), (3, 1), (None, 1), (1, None)])
def test_using_a_carried_gadget_spends_resources_once(uses: int | None, battery: int | None) -> None:
    gadget = Gadget("tool", uses, battery, detectable=False)
    actor = Actor("lee", "lab", (1, 2), [gadget])
    events = EventBus()
    uses_seen: list[GadgetUsed] = []
    events.subscribe(GadgetUsed, uses_seen.append)
    assert actor.use_gadget(Gadget("tool", uses, battery, False), events) is None
    remaining = actor.use_gadget(gadget, events)
    assert remaining == Gadget("tool", None if uses is None else uses - 1,
                              None if battery is None else battery - 1, False)
    assert actor.inventory == [remaining]
    assert actor.use_gadget(remaining, events) is None
    assert actor.use_gadget(gadget, events) is None
    assert uses_seen == [GadgetUsed("lee", "tool", "lab", (1, 2), False)]


def test_legacy_implant_and_depleted_gadget_round_trip(tmp_path: Path) -> None:
    world = World([Room("lab", "Lab")], actors=[Actor("lee", "lab", (0, 0), [RogueImplant("probe"), Gadget("tool", 1)])])
    actor = world.actors[0]
    implant, tool = actor.inventory
    assert isinstance(implant, Gadget)
    assert actor.use_gadget(implant, world.cabling.events) == RogueImplant("probe")
    actor.use_gadget(tool, world.cabling.events)
    path = tmp_path / "lab.yaml"
    save_world(world, path)
    assert load_world(path).actors == [actor]
