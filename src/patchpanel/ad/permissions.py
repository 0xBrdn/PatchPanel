from dataclasses import dataclass
from enum import StrEnum

from patchpanel.ad.domain import Domain, User


class Permission(StrEnum):
    READ = "read"
    WRITE = "write"
    EXECUTE = "execute"
    ADMIN = "admin"


@dataclass(frozen=True)
class AccessEntry:
    principal: str
    permission: Permission
    allow: bool

    def __post_init__(self) -> None:
        object.__setattr__(self, "principal", self.principal.casefold())
        object.__setattr__(self, "permission", Permission(self.permission))
        if type(self.allow) is not bool:
            raise ValueError("Access entry must explicitly allow or deny")


class ResourcePermissions:
    def __init__(self, domain: Domain) -> None:
        self.domain = domain
        self._acls: dict[tuple[str, str | None], tuple[AccessEntry, ...]] = {}

    def set_acl(self, server: str, entries: tuple[AccessEntry, ...], *, share: str | None = None) -> None:
        key = server.casefold(), share.casefold() if share is not None else None
        self._acls[key] = tuple(entries)

    def permits(self, user: User, server: str, permission: Permission, *, share: str | None = None) -> bool:
        """Evaluate this resource's ACL. Matching denies override grants for the same right."""
        account = user.name.casefold()
        if self.domain.users.get(account) is not user or user.locked:
            return False
        principals = self.domain.groups_for(account) | {account}
        key = server.casefold(), share.casefold() if share is not None else None
        allowed = False
        for entry in self._acls.get(key, ()):
            if entry.principal in principals and entry.permission == permission:
                if not entry.allow:
                    return False
                allowed = True
        return allowed
