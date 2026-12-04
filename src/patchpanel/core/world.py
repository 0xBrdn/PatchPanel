from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from patchpanel.addresses import normalize_mac
from patchpanel.core.events import DoorAccessed, EventBus
from patchpanel.core.spatial.lighting import RoomLighting


if TYPE_CHECKING:
    from patchpanel.core.security.badges import DoorController


@dataclass
class Room:
    id: str
    name: str
    lighting: RoomLighting = RoomLighting()


@dataclass
class Door:
    id: str
    room_a_id: str
    room_b_id: str
    locked: bool = False
    required_badge_level: int = 1

    def __post_init__(self) -> None:
        self.controller: DoorController | None = None
        if self.room_a_id == self.room_b_id:
            raise ValueError("A door must connect two different rooms")
        if self.required_badge_level < 0:
            raise ValueError("The required badge level must be nonnegative")

    def allows_access(self, badge_level: int | None = None) -> bool:
        return not self.locked or (
            badge_level is not None and badge_level >= self.required_badge_level
        )

    def attempt_access(
        self, events: EventBus, badge_level: int | None = None, *,
        badge_ids: tuple[str, ...] = (), from_room: str | None = None,
    ) -> bool:
        if self.controller is None:
            granted = self.allows_access(badge_level)
        else:
            granted = self.controller.scan(badge_ids, from_room, events)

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
            self.mac_address = normalize_mac(self.mac_address)


@dataclass
class PhysicalDevice:
    id: str
    kind: str
    room_id: str
    rack_id: str | None = None
    interfaces: list[NetworkInterface] = field(default_factory=list)
    monitor_on: bool = True
    screen_locked: bool = False
