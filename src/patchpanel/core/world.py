import re
from dataclasses import dataclass, field

from patchpanel.core.events import DoorAccessed, EventBus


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

    def attempt_access(self, events: EventBus, badge_level: int | None = None) -> bool:
        granted = self.allows_access(badge_level)
        events.publish(DoorAccessed(self.id, granted))
        return granted


@dataclass
class Rack:
    id: str
    room_id: str


@dataclass
class WallJack:
    id: str
    room_id: str
    admin_up: bool = True


@dataclass
class PatchPanel:
    id: str
    rack_id: str
    wall_jack_by_front_port: dict[str, str | None]


@dataclass
class NetworkInterface:
    id: str
    speed_mbps: int
    mac_address: str | None = None
    admin_up: bool = True
    link_up: bool = False

    def __post_init__(self) -> None:
        if self.speed_mbps <= 0:
            raise ValueError("Interface speed must be positive")
        if self.mac_address is not None:
            mac = self.mac_address.lower()
            if not re.fullmatch(r"[0-9a-f]{2}([:-])[0-9a-f]{2}(?:\1[0-9a-f]{2}){4}", mac):
                raise ValueError(f"Invalid MAC address: {self.mac_address}")
            self.mac_address = mac.replace("-", ":")


@dataclass
class PhysicalDevice:
    id: str
    kind: str
    room_id: str
    rack_id: str | None = None
    interfaces: list[NetworkInterface] = field(default_factory=list)
