from dataclasses import dataclass, field

from patchpanel.core.cabling import EthernetCable
from patchpanel.core.events import EventBus
from patchpanel.core.world import Door


@dataclass(frozen=True)
class Badge:
    id: str
    level: int

    def __post_init__(self) -> None:
        if self.level < 0:
            raise ValueError("Badge level must be nonnegative")


@dataclass(frozen=True)
class RogueImplant:
    id: str


@dataclass
class Actor:
    id: str
    room_id: str
    position: tuple[int, int]
    inventory: list[Badge | EthernetCable | RogueImplant] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.in_transit = False

    @property
    def badge_level(self) -> int | None:
        return max((item.level for item in self.inventory if isinstance(item, Badge)), default=None)

    def move_through(self, door: Door, arrival_position: tuple[int, int], events: EventBus) -> bool:
        if self.in_transit:
            return False
        if self.room_id == door.room_a_id:
            destination = door.room_b_id
        elif self.room_id == door.room_b_id:
            destination = door.room_a_id
        else:
            return False

        if not door.attempt_access(events, self.badge_level):
            return False
        self.room_id = destination
        self.position = arrival_position
        return True
