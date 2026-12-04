from dataclasses import dataclass, field
from enum import StrEnum


class HashFormat(StrEnum):
    NT = "NT"
    NETNTLMV2 = "NetNTLMv2"
    KRB5TGS = "krb5tgs"
    MD5CRYPT = "md5crypt"


@dataclass(frozen=True)
class HashRecord:
    format: HashFormat
    value: str = field(repr=False)

    def __post_init__(self) -> None:
        if not self.value.strip() or self.value.splitlines() != [self.value]:
            raise ValueError("Expected a single nonempty hash record")
