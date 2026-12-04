from enum import StrEnum

from patchpanel.core.actor import Badge
from patchpanel.core.floors import FloorPosition
from patchpanel.core.gadgets.jammer import RadioInterference
from patchpanel.core.clock import SimClock
from patchpanel.core.events import BadgeScanned, EventBus
from patchpanel.core.world import Door, NetworkInterface


class CredentialRegistry:
    def __init__(self) -> None:
        self._badges: dict[str, Badge] = {}
        self._revoked: set[str] = set()

    def register(self, badge: Badge) -> None:
        self._add(badge.id, badge)

    def clone(self, source_id: str, clone_id: str) -> Badge:
        credential = self._badges[source_id]
        self._add(clone_id, credential)
        return Badge(clone_id, credential.level)

    def _add(self, badge_id: str, credential: Badge) -> None:
        if badge_id in self._badges:
            raise ValueError(f"Duplicate badge ID: {badge_id}")
        self._badges[badge_id] = credential

    def lookup(self, badge_id: str) -> Badge | None:
        return self._badges.get(badge_id)

    def revoke(self, badge_id: str) -> None:
        self._revoked.add(self._badges[badge_id].id)

    def reinstate(self, badge_id: str) -> None:
        self._revoked.discard(self._badges[badge_id].id)

    def is_revoked(self, credential: Badge) -> bool:
        registered = self.lookup(credential.id)
        return registered is not None and registered.id in self._revoked


class FailureMode(StrEnum):
    FAIL_SECURE = "fail_secure"
    FAIL_OPEN = "fail_open"


class DoorController:
    def __init__(
        self, door: Door, registry: CredentialRegistry, clock: SimClock, *,
        failure_mode: FailureMode = FailureMode.FAIL_SECURE, anti_passback: bool = True,
        interface: NetworkInterface | None = None,
        position: FloorPosition | None = None, interference: RadioInterference | None = None,
    ) -> None:
        if door.controller is not None:
            raise ValueError(f"Door already has a controller: {door.id}")
        if (position is None) != (interference is None):
            raise ValueError("A simulated RFID receiver requires both position and interference field")
        self.position = position
        self.interference = interference
        self.door = door
        self.registry = registry
        self.clock = clock
        self.failure_mode = FailureMode(failure_mode)
        self.anti_passback = anti_passback
        self.interface = interface
        self.online = True
        self.access_log: list[BadgeScanned] = []
        self._last_entry: dict[str, str] = {}
        door.controller = self

    def _decision(self, credential: Badge | None, from_room: str | None) -> tuple[bool, str]:
        if from_room not in (self.door.room_a_id, self.door.room_b_id):
            return False, "Unknown reader side"
        if self.interference is not None and self.position is not None and self.interference.affects(self.position):
            return self.failure_mode == FailureMode.FAIL_OPEN, "Reader offline"
        if not self.online or (self.interface is not None and not (self.interface.admin_up and self.interface.link_up)):
            return self.failure_mode == FailureMode.FAIL_OPEN, self.failure_mode.value
        if not self.door.locked:
            return True, "Door unlocked"
        if credential is None:
            return False, "Unknown or missing badge"
        if self.registry.is_revoked(credential):
            return False, "Credential revoked"
        if credential.level < self.door.required_badge_level:
            return False, "Insufficient badge level"
        if self.anti_passback and self._last_entry.get(credential.id) == from_room:
            return False, "Anti-passback"
        return True, "Access granted"

    def scan(self, badge_ids: tuple[str, ...], from_room: str | None, events: EventBus) -> bool:
        """Present the first eligible badge and record one decision per access attempt."""
        for badge_id in badge_ids or (None,):
            credential = self.registry.lookup(badge_id) if badge_id is not None else None
            granted, reason = self._decision(credential, from_room)
            if granted:
                break
        if granted and credential is not None and from_room is not None:
            self._last_entry[credential.id] = from_room
        entry = BadgeScanned(self.door.id, badge_id, credential.id if credential else None,
                             from_room, self.clock.tick, granted, reason)
        self.access_log.append(entry)
        events.publish(entry)
        return granted
