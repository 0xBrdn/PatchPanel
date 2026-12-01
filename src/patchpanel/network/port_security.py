from dataclasses import dataclass
from enum import StrEnum


class ViolationMode(StrEnum):
    SHUTDOWN = "shutdown"
    RESTRICT = "restrict"


@dataclass(frozen=True)
class PortSecurity:
    enabled: bool = False
    max_mac: int = 1
    sticky: bool = False
    violation_mode: ViolationMode = ViolationMode.SHUTDOWN

    def __post_init__(self) -> None:
        if type(self.max_mac) is not int or self.max_mac < 1:
            raise ValueError("Maximum MAC count must be a positive integer")
        object.__setattr__(self, "violation_mode", ViolationMode(self.violation_mode))
