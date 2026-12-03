from dataclasses import dataclass
from enum import StrEnum

from patchpanel.core.actor import Actor
from patchpanel.core.events import EventBus
from patchpanel.core.world import Door


class ZoneKind(StrEnum):
    PARKING = "parking"
    LOBBY = "lobby"
    LOADING_DOCK = "loading_dock"


@dataclass(frozen=True)
class OutdoorZone:
    room_id: str
    kind: ZoneKind


@dataclass(frozen=True)
class Fence:
    room_a_id: str
    room_b_id: str
    gate: Door | None = None

    def __post_init__(self) -> None:
        if self.room_a_id == self.room_b_id:
            raise ValueError("A fence must separate two different rooms")
        if self.gate and {self.gate.room_a_id, self.gate.room_b_id} != {self.room_a_id, self.room_b_id}:
            raise ValueError("The gate must connect the rooms separated by the fence")

    def cross(self, actor: Actor, arrival_position: tuple[int, int], events: EventBus) -> bool:
        return self.gate is not None and actor.move_through(self.gate, arrival_position, events)
