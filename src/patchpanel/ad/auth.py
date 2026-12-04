from collections.abc import Callable
from dataclasses import dataclass, field
from enum import StrEnum
from math import isfinite
from secrets import token_bytes, token_urlsafe
from time import monotonic

from patchpanel.ad.domain import Domain, PasswordHash, TicketEncryption, User


class AuthMethod(StrEnum):
    NTLM = "NTLM"
    KERBEROS = "Kerberos"
    RADIUS = "RADIUS"


@dataclass(frozen=True)
class AuthTicket:
    domain: str
    username: str
    method: AuthMethod
    expires_at: float
    token: str = field(repr=False)


@dataclass(frozen=True)
class ServiceTicket:
    domain: str
    username: str
    spn: str
    encryption: TicketEncryption
    expires_at: float
    token: str = field(repr=False)


class AuthenticationService:
    def __init__(
        self, domain: Domain, *, lockout_threshold: int = 3, ticket_lifetime: float = 3600,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        if type(lockout_threshold) is not int or lockout_threshold < 1:
            raise ValueError("Lockout threshold must be a positive integer")
        if not isfinite(ticket_lifetime) or ticket_lifetime <= 0:
            raise ValueError("Ticket lifetime must be finite and positive")
        self.domain = domain
        self.lockout_threshold = lockout_threshold
        self.ticket_lifetime = ticket_lifetime
        self._clock = clock
        self._tickets: dict[str, tuple[AuthTicket, User]] = {}
        self._service_tickets: dict[str, tuple[ServiceTicket, str]] = {}
        self._ntlm_challenges: dict[bytes, tuple[str, float]] = {}

    def issue_service_ticket(self, tgt_token: str, spn: str, *, lifetime: float | None = None) -> ServiceTicket | None:
        duration = self.ticket_lifetime if lifetime is None else lifetime
        if not isfinite(duration) or duration <= 0:
            raise ValueError("Service ticket lifetime must be finite and positive")
        user = self.validate(tgt_token)
        if user is None:
            return None
        tgt, _ = self._tickets[tgt_token]
        principal = self.domain.service_principal(spn)
        if tgt.method != AuthMethod.KERBEROS or principal is None:
            return None
        if principal.encryption == TicketEncryption.RC4:
            client_policy = self.domain.workstation_policy(user.ou)
            service_policy = self.domain.workstation_policy(principal.account.ou)
            if client_policy.enforce_aes or service_policy.enforce_aes or client_policy.protected_users:
                return None
        now = self._clock()
        self._service_tickets = {token: entry for token, entry in self._service_tickets.items()
                                 if entry[0].expires_at > now}
        ticket = ServiceTicket(tgt.domain, user.name, principal.name, principal.encryption,
                               min(now + duration, tgt.expires_at), token_urlsafe(32))
        self._service_tickets[ticket.token] = ticket, tgt_token
        self.domain.record_service_ticket(user.name, principal)
        return ticket

    def validate_service_ticket(self, token: str, spn: str) -> User | None:
        entry = self._service_tickets.get(token)
        if entry is None:
            return None
        ticket, tgt_token = entry
        if ticket.spn.casefold() != spn.casefold():
            return None
        user = self.validate(tgt_token)
        if user is None or ticket.expires_at <= self._clock() or self.domain.service_principal(spn) is None:
            del self._service_tickets[token]
            return None
        return user

    def authenticate(
        self, username: str, password: str, method: AuthMethod = AuthMethod.KERBEROS
    ) -> AuthTicket | None:
        method = AuthMethod(method)
        if method == AuthMethod.NTLM:
            nonce = self.begin_ntlm(username)
            return self.finish_ntlm(nonce, password)
        user = self._verify(username, method, lambda stored: stored.matches(password))
        if user is None:
            return None
        return self._issue_ticket(user, method)

    def begin_ntlm(self, username: str) -> bytes:
        now = self._clock()
        self._ntlm_challenges = {nonce: entry for nonce, entry in self._ntlm_challenges.items() if entry[1] > now}
        nonce = token_bytes(32)
        self._ntlm_challenges[nonce] = username, now + 60
        return nonce

    def finish_ntlm(self, nonce: bytes, password: str) -> AuthTicket | None:
        entry = self._ntlm_challenges.pop(nonce, None)
        if entry is None:
            return None
        username, expires_at = entry
        if self._clock() >= expires_at:
            self.domain.record_logon(username, AuthMethod.NTLM, failure="Challenge expired")
            return None

        def verify(stored: PasswordHash) -> bool:
            response = PasswordHash.challenge_response(password, stored.salt, nonce)
            return stored.matches_response(nonce, response)

        user = self._verify(username, AuthMethod.NTLM, verify)
        return self._issue_ticket(user, AuthMethod.NTLM) if user is not None else None

    def _issue_ticket(self, user: User, method: AuthMethod) -> AuthTicket:
        now = self._clock()
        self._tickets = {token: entry for token, entry in self._tickets.items() if entry[0].expires_at > now}
        ticket = AuthTicket(self.domain.name, user.name, method, now + self.ticket_lifetime, token_urlsafe(32))
        self._tickets[ticket.token] = ticket, user
        if method == AuthMethod.KERBEROS:
            self.domain.record_tgt(user)
        return ticket

    def authenticate_radius(self, username: str, challenge: bytes, response: bytes) -> User | None:
        return self._verify(username, AuthMethod.RADIUS, lambda stored: stored.matches_response(challenge, response))

    def _verify(self, username: str, method: AuthMethod, verify: Callable[[PasswordHash], bool]) -> User | None:
        user = self.domain.users.get(username.casefold())
        if user is None:
            self.domain.record_logon(username, method, failure="Unknown account")
            return None
        if user.locked:
            self.domain.record_logon(user.name, method, failure="Account locked")
            return None
        if method == AuthMethod.NTLM and self.domain.workstation_policy(user.ou).protected_users:
            self.domain.record_logon(user.name, method, failure="NTLM disabled for protected users")
            return None
        if not verify(user.password_hash):
            user.failed_logins += 1
            if user.failed_logins >= self.lockout_threshold:
                user.locked = True
                self._tickets = {token: entry for token, entry in self._tickets.items() if entry[1] is not user}
            self.domain.record_logon(user.name, method, failure="Incorrect password")
            return None
        user.failed_logins = 0
        self.domain.record_logon(user.name, method)
        return user

    def session_user(self, token: str) -> User | None:
        entry = self._tickets.get(token)
        if entry is None:
            return None
        ticket, user = entry
        if ticket.expires_at <= self._clock() or user.locked or self.domain.users.get(ticket.username.casefold()) is not user:
            return None
        return user

    def validate(self, token: str) -> User | None:
        user = self.session_user(token)
        if user is None:
            self._tickets.pop(token, None)
        return user
