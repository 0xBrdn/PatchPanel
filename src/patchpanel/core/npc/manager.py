from collections.abc import Iterable
from typing import TYPE_CHECKING

from patchpanel.core.npc import NPC

if TYPE_CHECKING:
    from patchpanel.core.topology import World


class NPCManager:
    def __init__(self, world: "World", population_cap: int) -> None:
        if type(population_cap) is not int or population_cap < 0:
            raise ValueError("NPC population cap must be a nonnegative integer")
        self.world = world
        self.population_cap = population_cap
        if self.population > population_cap:
            raise ValueError("Existing NPC population exceeds the scenario cap")

    @property
    def population(self) -> int:
        return sum(isinstance(actor, NPC) for actor in self.world.actors)

    def spawn(self, npcs: Iterable[NPC]) -> None:
        batch = tuple(npcs)
        if self.population + len(batch) > self.population_cap:
            raise ValueError(f"NPC population would exceed the cap of {self.population_cap}")
        ids = {actor.id for actor in self.world.actors}
        rooms = {room.id for room in self.world.rooms}
        for npc in batch:
            if npc.id in ids:
                raise ValueError(f"Duplicate actor ID: {npc.id}")
            if npc.room_id not in rooms:
                raise ValueError(f"Unknown room for NPC {npc.id}: {npc.room_id}")
            ids.add(npc.id)
        self.world.actors.extend(batch)

    def despawn(self, npc_id: str) -> bool:
        for index, actor in enumerate(self.world.actors):
            if isinstance(actor, NPC) and actor.id == npc_id:
                del self.world.actors[index]
                return True
        return False
