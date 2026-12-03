from dataclasses import dataclass


@dataclass(frozen=True)
class FloorPosition:
    building_id: str
    floor_number: int
    x: int
    y: int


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

    @classmethod
    def single_floor(cls, room_ids: tuple[str, ...]) -> "Campus":
        return cls((Building("main", (Floor(0, room_ids),)),))

    def position_in_room(self, room_id: str, x: int, y: int) -> FloorPosition:
        for building in self.buildings:
            for floor in building.floors:
                if room_id in floor.room_ids:
                    return FloorPosition(building.id, floor.number, x, y)
        raise KeyError(room_id)
