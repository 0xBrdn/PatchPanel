from dataclasses import dataclass
from enum import StrEnum
from typing import ClassVar

TELNET_PORT = 23
SSH_PORT = 22


class RemoteProtocol(StrEnum):
    TELNET = "telnet"
    SSH = "ssh"


@dataclass(frozen=True)
class SessionBanner:
    """Initial Telnet greeting or SSH identification string."""

    protocol: RemoteProtocol
    text: str
    encrypted: ClassVar[bool] = False


@dataclass(frozen=True)
class _SessionMessage:
    protocol: RemoteProtocol

    @property
    def encrypted(self) -> bool:
        return self.protocol == RemoteProtocol.SSH


@dataclass(frozen=True)
class AuthResult(_SessionMessage):
    accepted: bool


@dataclass(frozen=True)
class SessionData(_SessionMessage):
    payload: bytes


type RemoteAccessMessage = SessionBanner | AuthResult | SessionData
