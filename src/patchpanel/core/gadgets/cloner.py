from collections.abc import Callable
from dataclasses import dataclass, replace
from math import dist, isfinite
from typing import TYPE_CHECKING

from patchpanel.core.actor import Actor
from patchpanel.core.events import GadgetUsed
from patchpanel.core.gadgets import BlankCard, Gadget
from patchpanel.core.npc import NPC
from patchpanel.core.security.badges import CredentialRegistry

if TYPE_CHECKING:
    from patchpanel.core.topology import World


@dataclass(frozen=True, kw_only=True)
class RFIDCloner(Gadget):
    radius_tiles: float
    dwell_ticks: int
    credential_id: str | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if not isfinite(self.radius_tiles) or self.radius_tiles < 0:
            raise ValueError("Cloner radius must be finite and nonnegative")
        if type(self.dwell_ticks) is not int or self.dwell_ticks < 1:
            raise ValueError("Cloner dwell must be a positive number of ticks")

    def start(
        self, world: "World", holder: Actor, target: NPC, badge_id: str, registry: CredentialRegistry,
        *, progress: Callable[[int | None], None] | None = None,
    ) -> bool:
        """Sample the two game actors on each tick until the dwell completes or contact is lost."""
        remaining = self.consume()
        credential = registry.lookup(badge_id)
        if remaining is None or credential is None or holder is target or not isinstance(target, NPC):
            return False

        def in_range() -> bool:
            return (
                any(actor is holder for actor in world.actors) and any(actor is target for actor in world.actors)
                and any(item is self for item in holder.inventory) and badge_id in target.badge_ids
                and not holder.in_transit and not target.in_transit and holder.room_id == target.room_id
                and dist(holder.position, target.position) <= self.radius_tiles
            )

        if not in_range():
            return False
        deadline = world.clock.tick + self.dwell_ticks

        def sample() -> None:
            if not in_range():
                if progress is not None:
                    progress(None)
                return
            if progress is not None:
                progress(self.dwell_ticks - (deadline - world.clock.tick))
            if world.clock.tick < deadline:
                world.clock.schedule(1, sample)
                return
            index = next(i for i, item in enumerate(holder.inventory) if item is self)
            holder.inventory[index] = replace(remaining, credential_id=credential.id)
            world.cabling.events.publish(GadgetUsed(holder.id, self.id, holder.room_id, holder.position, self.detectable))

        world.clock.schedule(1, sample)
        return True

    def write_card(self, holder: Actor, blank: BlankCard, registry: CredentialRegistry) -> bool:
        if self.credential_id is None or not any(item is self for item in holder.inventory):
            return False
        for index, item in enumerate(holder.inventory):
            if item is blank:
                holder.inventory[index] = registry.clone(self.credential_id, blank.id)
                return True
        return False
