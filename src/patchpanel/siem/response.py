from collections.abc import Callable, Iterable
from dataclasses import dataclass
from time import monotonic
from typing import Literal

from patchpanel.ad.domain import Domain
from patchpanel.core.security.badges import CredentialRegistry
from patchpanel.core.world import Door, PhysicalDevice
from patchpanel.network.acl import IPv4Acl
from patchpanel.network.router import Router


@dataclass(frozen=True)
class ResponseEntry:
    sequence: int
    timestamp: float
    actor: str
    action: str
    targets: tuple[str, ...]
    undoes: int | None = None


class ResponseActions:
    def __init__(self, *, clock: Callable[[], float] = monotonic) -> None:
        self._clock = clock
        self._audit: list[ResponseEntry] = []
        self._pending: list[tuple[ResponseEntry, Callable[[], None]]] = []

    @property
    def audit(self) -> tuple[ResponseEntry, ...]:
        return tuple(self._audit)

    def _apply(self, actor: str, action: str, targets: tuple[str, ...],
               apply: Callable[[], None], restore: Callable[[], None]) -> ResponseEntry:
        entry = ResponseEntry(len(self._audit) + 1, self._clock(), actor, action, targets)
        apply()
        self._audit.append(entry)
        self._pending.append((entry, restore))
        return entry

    def undo(self, actor: str) -> ResponseEntry:
        if not self._pending:
            raise ValueError("No response action to undo")
        previous, restore = self._pending[-1]
        entry = ResponseEntry(len(self._audit) + 1, self._clock(), actor, "undo", previous.targets, previous.sequence)
        restore()
        self._pending.pop()
        self._audit.append(entry)
        return entry

    def shut_port(self, actor: str, device: PhysicalDevice, port_id: str) -> ResponseEntry:
        port = next((p for p in device.interfaces if p.id == port_id), None)
        if port is None:
            raise ValueError(f"Unknown port: {port_id}")
        before = port.admin_up
        return self._apply(actor, "shut_port", (device.id, port_id), lambda: setattr(port, "admin_up", False),
                           lambda: setattr(port, "admin_up", before))

    def apply_acl(self, actor: str, router: Router, port_id: str, direction: Literal["in", "out"],
                  acl: IPv4Acl | int) -> ResponseEntry:
        before = router.bound_acl(port_id, direction)
        return self._apply(actor, "apply_acl", (router.device.id, port_id, direction),
                           lambda: router.bind_acl(port_id, direction, acl),
                           lambda: router.bind_acl(port_id, direction, before))

    def disable_account(self, actor: str, domain: Domain, account: str) -> ResponseEntry:
        user = domain.users[account.casefold()]
        before = user.locked
        return self._apply(actor, "disable_account", (domain.name, user.name), lambda: setattr(user, "locked", True),
                           lambda: setattr(user, "locked", before))

    def revoke_badge(self, actor: str, registry: CredentialRegistry, badge_id: str) -> ResponseEntry:
        badge = registry.lookup(badge_id)
        if badge is None:
            raise ValueError(f"Unknown badge: {badge_id}")
        restore = registry.revoke if registry.is_revoked(badge) else registry.reinstate
        return self._apply(actor, "revoke_badge", (badge_id,), lambda: registry.revoke(badge_id),
                           lambda: restore(badge_id))

    def lock_doors(self, actor: str, doors: Iterable[Door]) -> ResponseEntry:
        prior = [(door, door.locked) for door in doors]
        if not prior:
            raise ValueError("Expected at least one door")

        def lock() -> None:
            for door, _ in prior:
                door.locked = True

        def restore() -> None:
            for door, locked in prior:
                door.locked = locked

        return self._apply(actor, "lock_doors", tuple(door.id for door, _ in prior), lock, restore)
