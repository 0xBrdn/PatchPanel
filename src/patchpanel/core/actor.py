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

    def move_through(self, door: Door, arrival_position: tuple[int, int], events: EventBus) -> bool:
        if self.room_id == door.room_a_id:
            destination = door.room_b_id
        elif self.room_id == door.room_b_id:
            destination = door.room_a_id
        else:
            return False

        levels = (item.level for item in self.inventory if isinstance(item, Badge))
        badge_level = max(levels, default=None)
        if not door.attempt_access(events, badge_level):
            return False
        self.room_id = destination
        self.position = arrival_position
        return True
