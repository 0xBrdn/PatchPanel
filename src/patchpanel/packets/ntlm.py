from dataclasses import dataclass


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


type NtlmMessage = NtlmNegotiate | NtlmChallenge | NtlmAuthenticate
