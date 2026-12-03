from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class NtlmNegotiate:
    flags: int


@dataclass(frozen=True)
class NtlmChallenge:
    target_name: str
    flags: int


@dataclass(frozen=True)
class NtlmAuthenticate:
    domain: str
    username: str
    workstation: str
    response_version: Literal[1, 2] | None = None


type NtlmMessage = NtlmNegotiate | NtlmChallenge | NtlmAuthenticate
