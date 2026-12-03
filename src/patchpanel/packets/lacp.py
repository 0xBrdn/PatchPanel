from dataclasses import dataclass
from enum import IntFlag

from patchpanel.addresses import normalize_mac

LACP_ETHERTYPE = 0x8809
LACP_GROUP_MAC = "01:80:c2:00:00:02"


class LacpState(IntFlag):
    ACTIVITY = 1
    TIMEOUT = 2
    AGGREGATION = 4
    SYNCHRONIZATION = 8
    COLLECTING = 16
    DISTRIBUTING = 32
    DEFAULTED = 64
    EXPIRED = 128


@dataclass(frozen=True)
class LacpPortInfo:
    system_mac: str
    key: int
    port: int
    state: LacpState
    system_priority: int = 32768
    port_priority: int = 32768

    def __post_init__(self) -> None:
        object.__setattr__(self, "system_mac", normalize_mac(self.system_mac))
        if not all(0 <= n <= 65535 for n in (self.key, self.port, self.system_priority, self.port_priority)):
            raise ValueError("LACP key, port and priorities must fit in 16 bits")


@dataclass(frozen=True)
class LacpPdu:
    actor: LacpPortInfo
    partner: LacpPortInfo
