from __future__ import annotations

import hashlib
import hmac
import secrets
from dataclasses import dataclass, field
from enum import StrEnum

from patchpanel.ad.events import EventId, SecurityEvent
from patchpanel.ad.policy import PasswordPolicy, WorkstationPolicy


@dataclass(frozen=True)
class PasswordHash:
    salt: bytes = field(repr=False)
    digest: bytes = field(repr=False)

    @classmethod
    def from_password(cls, password: str) -> PasswordHash:
        salt = secrets.token_bytes(16)
        return cls(salt, cls._derive(password, salt))

    @staticmethod
    def _derive(password: str, salt: bytes) -> bytes:
        return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 600_000)

    @classmethod
    def challenge_response(cls, password: str, salt: bytes, challenge: bytes) -> bytes:
        return hmac.digest(cls._derive(password, salt), challenge, "sha256")

    def matches_response(self, challenge: bytes, response: bytes) -> bool:
        return hmac.compare_digest(hmac.digest(self.digest, challenge, "sha256"), response)

    def matches(self, password: str) -> bool:
        return hmac.compare_digest(self.digest, self._derive(password, self.salt))


@dataclass(frozen=True)
class OrganizationalUnit:
    name: str
    parent: OrganizationalUnit | None = None


@dataclass
class User:
    name: str
    ou: OrganizationalUnit | None
    password_hash: PasswordHash = field(repr=False)
    failed_logins: int = 0
    locked: bool = False
    preauth_required: bool = True
    unconstrained_delegation: bool = False
    delegation_targets: frozenset[str] = frozenset()
    trusted_delegators: tuple[User, ...] = field(default=(), repr=False, compare=False)


@dataclass
class Group:
    name: str
    ou: OrganizationalUnit | None
    members: set[str] = field(default_factory=set)
    privileged: bool = False
    local: bool = False


class TicketEncryption(StrEnum):
    AES = "AES"
    RC4 = "RC4"


@dataclass(frozen=True)
class ServicePrincipal:
    name: str
    account: User
    encryption: TicketEncryption


def _key(name: str) -> str:
    if not name or name != name.strip():
        raise ValueError("Directory names must be nonempty and have no surrounding whitespace")
    return name.casefold()


class Domain:
    def __init__(self, name: str, *, password_policy: PasswordPolicy = PasswordPolicy()) -> None:
        _key(name)
        self.name = name
        self.password_policy = password_policy
        self._security_events: list[SecurityEvent] = []
        self._policies: dict[OrganizationalUnit | None, WorkstationPolicy] = {}
        self.users: dict[str, User] = {}
        self._services: dict[str, ServicePrincipal] = {}
        self.groups: dict[str, Group] = {}
        self._ous: dict[tuple[OrganizationalUnit | None, str], OrganizationalUnit] = {}

    @property
    def security_events(self) -> tuple[SecurityEvent, ...]:
        return tuple(self._security_events)

    def record_logon(self, account: str, method: str, *, failure: str | None = None) -> None:
        if method == "NTLM" or (method == "Kerberos" and failure == "Incorrect password"):
            event_id = EventId.CREDENTIALS_VALIDATED if method == "NTLM" else EventId.KERBEROS_PREAUTH_FAILED
            self._security_events.append(SecurityEvent(
                event_id=event_id, domain=self.name, account=account, method=method, reason=failure,
            ))
        self._security_events.append(SecurityEvent(
            event_id=EventId.LOGON if failure is None else EventId.FAILED_LOGON,
            domain=self.name, account=account, method=method, reason=failure,
        ))

        if failure is None and account.casefold() in self.users:
            if any(self.groups[name].privileged for name in self.groups_for(account)):
                self._security_events.append(SecurityEvent(
                    event_id=EventId.SPECIAL_PRIVILEGES_ASSIGNED, domain=self.name, account=account, method=method,
                ))

    def record_share_access(self, account: str, server: str, share: str) -> None:
        self._security_events.append(SecurityEvent(
            event_id=EventId.NETWORK_SHARE_ACCESSED, domain=self.name, account=account, share=f"//{server}/{share}",
        ))

    def record_tgt(self, user: User) -> None:
        self._security_events.append(SecurityEvent(
            event_id=EventId.TGT_ISSUED, domain=self.name, account=user.name,
            method="Kerberos", preauth_required=user.preauth_required or bool(self.workstation_policy(user.ou).require_preauth),
        ))

    def record_service_ticket(self, account: str, principal: ServicePrincipal) -> None:
        self._security_events.append(SecurityEvent(
            event_id=EventId.SERVICE_TICKET_ISSUED, domain=self.name, account=account,
            method="Kerberos", spn=principal.name, ticket_encryption=principal.encryption.value,
        ))

    @property
    def organizational_units(self) -> tuple[OrganizationalUnit, ...]:
        return tuple(self._ous.values())

    def _check_ou(self, ou: OrganizationalUnit | None) -> None:
        if ou is not None and self._ous.get((ou.parent, _key(ou.name))) is not ou:
            raise ValueError("Organizational unit does not belong to this domain")

    def add_ou(self, name: str, parent: OrganizationalUnit | None = None) -> OrganizationalUnit:
        self._check_ou(parent)
        key = parent, _key(name)
        if key in self._ous:
            raise ValueError(f"Organizational unit already exists: {name}")
        unit = OrganizationalUnit(name, parent)
        self._ous[key] = unit
        return unit

    def _account_key(self, name: str, ou: OrganizationalUnit | None) -> str:
        self._check_ou(ou)
        key = _key(name)
        if key in self.users or key in self.groups:
            raise ValueError(f"Account already exists: {name}")
        return key

    def add_user(
        self, name: str, password: str, ou: OrganizationalUnit | None = None, *, preauth_required: bool = True,
    ) -> User:
        key = self._account_key(name, ou)
        self.password_policy.validate(password)
        user = User(name, ou, PasswordHash.from_password(password), preauth_required=preauth_required)
        self.users[key] = user
        self._security_events.append(SecurityEvent(event_id=EventId.USER_ACCOUNT_CREATED, domain=self.name, account=name))
        return user

    def set_password(self, account: str, password: str) -> None:
        user = self.users.get(_key(account))
        if user is None:
            raise ValueError(f"Unknown user: {account}")
        self.password_policy.validate(password)
        user.password_hash = PasswordHash.from_password(password)

    def register_service(self, spn: str, account: str, encryption: TicketEncryption = TicketEncryption.AES) -> None:
        key = _key(spn)
        service, separator, instance = key.partition("/")
        if not service or not separator or not instance or any(char.isspace() for char in key):
            raise ValueError("Expected a service principal name of the form service/instance")
        if key in self._services:
            raise ValueError(f"Service principal already registered: {spn}")
        user = self.users.get(_key(account))
        if user is None:
            raise ValueError(f"Unknown service account: {account}")
        self._services[key] = ServicePrincipal(spn, user, TicketEncryption(encryption))

    def service_principal(self, spn: str) -> ServicePrincipal | None:
        principal = self._services.get(spn.casefold())
        if principal is None or principal.account.locked:
            return None
        if self.users.get(principal.account.name.casefold()) is not principal.account:
            return None
        return principal

    def permits_delegation(self, source_spn: str, target_spn: str) -> bool:
        source = self.service_principal(source_spn)
        target = self.service_principal(target_spn)
        if source is None or target is None:
            return False
        account = source.account
        return (
            account.unconstrained_delegation
            or any(spn.casefold() == target.name.casefold() for spn in account.delegation_targets)
            or any(trusted is account for trusted in target.account.trusted_delegators)
        )

    def set_workstation_policy(self, ou: OrganizationalUnit | None, policy: WorkstationPolicy | None) -> None:
        self._check_ou(ou)
        if policy is None:
            self._policies.pop(ou, None)
        else:
            self._policies[ou] = policy

    def workstation_policy(self, ou: OrganizationalUnit | None) -> WorkstationPolicy:
        self._check_ou(ou)
        layers = []
        while ou is not None:
            if ou in self._policies:
                layers.append(self._policies[ou])
            ou = ou.parent
        effective = self._policies.get(None, WorkstationPolicy())
        for layer in reversed(layers):
            effective = effective.overlay(layer)
        return effective

    def permits_local_admin(self, user: User, workstation_ou: OrganizationalUnit | None, *, local_admin: bool) -> bool:
        if not local_admin or user.locked or self.users.get(user.name.casefold()) is not user:
            return False
        groups = self.workstation_policy(workstation_ou).local_admin_groups
        return groups is None or not groups.isdisjoint(self.groups_for(user.name))

    def add_group(self, name: str, ou: OrganizationalUnit | None = None, *, privileged: bool = False, local: bool = False) -> Group:
        key = self._account_key(name, ou)
        group = Group(name, ou, privileged=privileged, local=local)
        self.groups[key] = group
        return group

    def add_member(self, group: str, member: str) -> None:
        target = self.groups.get(_key(group))
        if target is None:
            raise ValueError(f"Unknown group: {group}")
        key = _key(member)
        if key not in self.users and key not in self.groups:
            raise ValueError(f"Unknown directory account: {member}")
        if any(existing.casefold() == key for existing in target.members):
            return
        target.members.add(key)
        if target.privileged or target.local:
            account = self.users.get(key) or self.groups[key]
            self._security_events.append(SecurityEvent(
                event_id=EventId.LOCAL_GROUP_MEMBER_ADDED if target.local else EventId.PRIVILEGED_GROUP_MEMBER_ADDED,
                domain=self.name, account=account.name, group=target.name,
            ))

    def groups_for(self, account: str) -> frozenset[str]:
        """Return the case-folded names of all containing groups, including nested membership."""
        key = _key(account)
        if key not in self.users and key not in self.groups:
            raise ValueError(f"Unknown directory account: {account}")
        parents: dict[str, set[str]] = {}
        for name, group in self.groups.items():
            for member in group.members:
                parents.setdefault(member.casefold(), set()).add(name)
        visited = {key}
        pending = [key]
        while pending:
            for parent in parents.get(pending.pop(), ()):
                if parent not in visited:
                    visited.add(parent)
                    pending.append(parent)
        return frozenset(visited - {key})
