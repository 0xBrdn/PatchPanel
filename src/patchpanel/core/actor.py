from collections.abc import Set
from dataclasses import dataclass, field

from patchpanel.core.cabling import EthernetCable
from patchpanel.core.events import EventBus, FootstepEmitted, GadgetUsed
from patchpanel.core.gadgets import BlankCard, Gadget, RogueImplant as RogueImplant
from patchpanel.core.spatial.grid import Position, TileGrid
from patchpanel.core.spatial.noise import MovementMode, footstep_level
from patchpanel.core.world import Door


@dataclass(frozen=True)
class Badge:
    id: str
    level: int

    def __post_init__(self) -> None:
        if self.level < 0:
            raise ValueError("Badge level must be nonnegative")


@dataclass
class Actor:
    id: str
    room_id: str
    position: tuple[int, int]
    inventory: list[Badge | BlankCard | EthernetCable | Gadget] = field(default_factory=list)
    movement_mode: MovementMode = MovementMode.WALK

    def __post_init__(self) -> None:
        self.in_transit = False

    @property
    def badge_level(self) -> int | None:
        return max((item.level for item in self.inventory if isinstance(item, Badge)), default=None)

    @property
    def badge_ids(self) -> tuple[str, ...]:
        return tuple(item.id for item in self.inventory if isinstance(item, Badge))

    def use_gadget(self, gadget: Gadget, events: EventBus) -> Gadget | None:
        for index, item in enumerate(self.inventory):
            if item is gadget:
                remaining = gadget.consume()
                if remaining is not None:
                    self.inventory[index] = remaining
                    events.publish(GadgetUsed(self.id, gadget.id, self.room_id, self.position, gadget.detectable))
                return remaining
        return None

    def step(
        self, destination: Position, grid: TileGrid, events: EventBus, *,
        closed_doors: Set[Position] = frozenset(),
    ) -> bool:
        """Move one cardinal tile within the room and publish its footstep."""
        x, y = self.position
        if self.in_transit or not grid.contains(x, y) or not grid.contains(*destination):
            return False
        tile = grid.tile_at(*destination)
        if abs(x - destination[0]) + abs(y - destination[1]) != 1 or tile.blocks_movement or destination in closed_doors:
            return False
        self.position = destination
        level = footstep_level(tile.surface, self.movement_mode)
        events.publish(FootstepEmitted(self.id, self.room_id, destination, level, tile.surface, self.movement_mode))
        return True

    def move_through(self, door: Door, arrival_position: tuple[int, int], events: EventBus) -> bool:
        if self.in_transit:
            return False
        if self.room_id == door.room_a_id:
            destination = door.room_b_id
        elif self.room_id == door.room_b_id:
            destination = door.room_a_id
        else:
            return False

        if not door.attempt_access(events, self.badge_level, badge_ids=self.badge_ids, from_room=self.room_id):
            return False
        self.room_id = destination
        self.position = arrival_position
        return True
