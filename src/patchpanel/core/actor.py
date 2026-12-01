from dataclasses import dataclass, field

from patchpanel.core.cabling import EthernetCable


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
