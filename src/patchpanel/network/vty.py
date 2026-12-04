from dataclasses import dataclass

from patchpanel.ad.domain import PasswordHash
from patchpanel.packets.remote_access import AuthResult, RemoteAccessMessage, RemoteProtocol, SessionBanner, SessionData


@dataclass
class VtyLine:
    transports: frozenset[RemoteProtocol] = frozenset()
    login_local: bool = False
    occupied: bool = False


class VtyAccess:
    def __init__(self) -> None:
        self.lines: dict[int, VtyLine] = {}
        self.users: dict[str, PasswordHash] = {}
        self.enable_secret: PasswordHash | None = None
        self.rsa_bits: int | None = None
        self.ssh_v2 = False
        self.aaa_enabled = False
        self.default_local = False

    def select(self, first: int, last: int) -> range:
        if not 0 <= first <= last <= 15:
            raise ValueError("VTY lines must be between 0 and 15 in ascending order")
        numbers = range(first, last + 1)
        for number in numbers:
            if number not in self.lines:
                self.lines[number] = VtyLine()
        return numbers

    def login(
        self, protocol: RemoteProtocol, username: str, password: str
    ) -> tuple[int | None, tuple[RemoteAccessMessage, ...]]:
        if protocol == RemoteProtocol.SSH and not (self.ssh_v2 and self.rsa_bits):
            return None, ()
        for number, line in sorted(self.lines.items()):
            if line.occupied or protocol not in line.transports:
                continue
            local = line.login_local or (self.aaa_enabled and self.default_local)
            account = self.users.get(username)
            accepted = local and account is not None and account.matches(password)
            ssh = protocol == RemoteProtocol.SSH
            banner = SessionBanner(protocol, "SSH-2.0-PatchPanel" if ssh else "User Access Verification")
            data = SessionData(protocol, b"" if ssh else f"username={username} password=[redacted]".encode())
            line.occupied = accepted
            return number if accepted else None, (banner, data, AuthResult(protocol, accepted))
        return None, ()
