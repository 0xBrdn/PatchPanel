from collections.abc import Callable
from dataclasses import dataclass

from patchpanel.core.clock import SimClock
from patchpanel.core.world import Door


@dataclass(frozen=True)
class FloorPosition:
    building_id: str
    floor_number: int
    x: int
    y: int


@dataclass(frozen=True)
class Stairs:
    id: str
    start: FloorPosition
    end: FloorPosition
    traversal_ticks: int
    noisy: bool = True
    door: Door | None = None

    def __post_init__(self) -> None:
        if self.start.building_id != self.end.building_id or self.start.floor_number == self.end.floor_number:
            raise ValueError("Stairs must connect different floors of the same building")
        if type(self.traversal_ticks) is not int or self.traversal_ticks < 1:
            raise ValueError("Stair traversal time must be a positive number of whole ticks")

    def traverse(
        self,
        origin: FloorPosition,
        clock: SimClock,
        on_arrival: Callable[[FloorPosition], None],
        badge_level: int | None = None,
    ) -> bool:
        if origin == self.start:
            destination = self.end
        elif origin == self.end:
            destination = self.start
        else:
            return False
        if self.door is not None and not self.door.allows_access(badge_level):
            return False
        clock.schedule(self.traversal_ticks, lambda: on_arrival(destination))
        return True


@dataclass(frozen=True)
class Floor:
    number: int
    room_ids: tuple[str, ...]


@dataclass(frozen=True)
class Building:
    id: str
    floors: tuple[Floor, ...]

    def __post_init__(self) -> None:
        if len({floor.number for floor in self.floors}) != len(self.floors):
            raise ValueError(f"Duplicate floor number in building {self.id}")


@dataclass(frozen=True)
class Campus:
    buildings: tuple[Building, ...]
    stairs: tuple[Stairs, ...] = ()

    def __post_init__(self) -> None:
        if len({building.id for building in self.buildings}) != len(self.buildings):
            raise ValueError("Duplicate building ID")
        seen: set[str] = set()
        for building in self.buildings:
            for floor in building.floors:
                for room in floor.room_ids:
                    if room in seen:
                        raise ValueError(f"Duplicate room assignment: {room}")
                    seen.add(room)

        if len({stair.id for stair in self.stairs}) != len(self.stairs):
            raise ValueError("Duplicate stairs ID")
        floors = {(building.id, floor.number) for building in self.buildings for floor in building.floors}
        for stair in self.stairs:
            for landing in (stair.start, stair.end):
                if (landing.building_id, landing.floor_number) not in floors:
                    raise ValueError(f"Unknown floor for stairs {stair.id}: {landing}")

    @classmethod
    def single_floor(cls, room_ids: tuple[str, ...]) -> "Campus":
        return cls((Building("main", (Floor(0, room_ids),)),))

    def position_in_room(self, room_id: str, x: int, y: int) -> FloorPosition:
        for building in self.buildings:
            for floor in building.floors:
                if room_id in floor.room_ids:
                    return FloorPosition(building.id, floor.number, x, y)
        raise KeyError(room_id)
