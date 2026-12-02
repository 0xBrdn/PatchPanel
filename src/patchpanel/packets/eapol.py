from dataclasses import dataclass
from typing import ClassVar


EAPOL_ETHERTYPE = 0x888E
PAE_GROUP_MAC = "01:80:c2:00:00:03"


@dataclass(frozen=True)
class EapolStart:
    packet_type: ClassVar[int] = 1


@dataclass(frozen=True)
class _EapPacket:
    packet_type: ClassVar[int] = 0
    identifier: int

    def __post_init__(self) -> None:
        if not 0 <= self.identifier <= 255:
            raise ValueError("EAP identifier must be between 0 and 255")


@dataclass(frozen=True)
class EapRequestIdentity(_EapPacket):
    code: ClassVar[int] = 1
    eap_type: ClassVar[int] = 1
    data: bytes = b""


@dataclass(frozen=True)
class EapRequestMd5(_EapPacket):
    code: ClassVar[int] = 1
    eap_type: ClassVar[int] = 4
    challenge: bytes


@dataclass(frozen=True)
class EapDirectoryChallenge(_EapPacket):
    """Simulator-specific directory challenge using the account's password salt."""

    code: ClassVar[int] = 1
    eap_type: ClassVar[int] = 255
    challenge: bytes
    salt: bytes


@dataclass(frozen=True)
class EapResponse(_EapPacket):
    code: ClassVar[int] = 2
    eap_type: int = 1
    data: bytes = b""

    def __post_init__(self) -> None:
        super().__post_init__()
        if not 1 <= self.eap_type <= 255:
            raise ValueError("EAP response type must be between 1 and 255")


@dataclass(frozen=True)
class EapSuccess(_EapPacket):
    code: ClassVar[int] = 3


@dataclass(frozen=True)
class EapFailure(_EapPacket):
    code: ClassVar[int] = 4


type EapolPayload = EapolStart | EapRequestIdentity | EapRequestMd5 | EapDirectoryChallenge | EapResponse | EapSuccess | EapFailure
