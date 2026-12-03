from collections.abc import Mapping
from dataclasses import dataclass
from random import Random

from patchpanel.core.actor import Actor
from patchpanel.core.clock import SimClock
from patchpanel.core.events import Event, EventBus
from patchpanel.core.npc import BadgeDoorCrossed, Role


@dataclass(frozen=True)
class TailgateOpportunity:
    crossing: BadgeDoorCrossed
    expires_at_tick: int


@dataclass(frozen=True)
class Tailgated(Event):
    actor_id: str
    npc_id: str
    door_id: str
    noticed: bool


class Tailgating:
    def __init__(
        self, clock: SimClock, events: EventBus, rng: Random, *, window_ticks: int,
        reaction_chances: Mapping[Role, float],
    ) -> None:
        if type(window_ticks) is not int or window_ticks < 1:
            raise ValueError("Tailgate window must be a positive number of ticks")
        if set(reaction_chances) != set(Role) or any(not 0 <= p <= 1 for p in reaction_chances.values()):
            raise ValueError("Each NPC role requires a reaction chance between zero and one")
        self._clock = clock
        self._events = events
        self._rng = rng
        self._window_ticks = window_ticks
        self._chances = dict(reaction_chances)
        self._windows: dict[str, TailgateOpportunity] = {}
        events.subscribe(BadgeDoorCrossed, self._open)

    def _open(self, crossing: BadgeDoorCrossed) -> None:
        self._windows[crossing.door_id] = TailgateOpportunity(crossing, self._clock.tick + self._window_ticks)

    def opportunity(self, door_id: str) -> TailgateOpportunity | None:
        window = self._windows.get(door_id)
        if window is not None and self._clock.tick >= window.expires_at_tick:
            del self._windows[door_id]
            return None
        return window

    def follow(self, actor: Actor, door_id: str) -> bool:
        window = self.opportunity(door_id)
        if window is None:
            return False
        crossing = window.crossing
        if actor.in_transit or actor.id == crossing.npc_id or actor.room_id != crossing.from_room:
            return False
        x, y = crossing.entrance
        if abs(actor.position[0] - x) + abs(actor.position[1] - y) > 1:
            return False
        del self._windows[door_id]
        actor.room_id = crossing.to_room
        actor.position = crossing.exit
        noticed = self._rng.random() < self._chances[crossing.role]
        self._events.publish(Tailgated(actor.id, crossing.npc_id, door_id, noticed))
        return True
