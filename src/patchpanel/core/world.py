from dataclasses import dataclass


@dataclass
class Room:
    id: str
    name: str


@dataclass
class Door:
    id: str
    room_a_id: str
    room_b_id: str
    locked: bool = False
    required_badge_level: int = 1

    def __post_init__(self) -> None:
        if self.room_a_id == self.room_b_id:
            raise ValueError("A door must connect two different rooms")
        if self.required_badge_level < 0:
            raise ValueError("The required badge level must be nonnegative")

    def allows_access(self, badge_level: int | None = None) -> bool:
        return not self.locked or (
            badge_level is not None and badge_level >= self.required_badge_level
        )


@dataclass
class Rack:
    id: str
    room_id: str


@dataclass
class WallJack:
    id: str
    room_id: str


@dataclass
class PhysicalDevice:
    id: str
    kind: str
    room_id: str
    rack_id: str | None = None
