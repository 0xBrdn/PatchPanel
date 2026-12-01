from dataclasses import dataclass
from math import isfinite

from patchpanel.addresses import normalize_mac
from patchpanel.core.world import PhysicalDevice
from patchpanel.packets.frame import EthernetFrame


@dataclass(frozen=True)
class MacEntry:
    port_id: str
    last_seen: float


class Switch:
    def __init__(self, device: PhysicalDevice, aging_seconds: float = 300) -> None:
        if not isfinite(aging_seconds) or aging_seconds <= 0:
            raise ValueError("MAC aging time must be finite and positive")
        self.device = device
        self.aging_seconds = aging_seconds
        self._table: dict[tuple[int | None, str], MacEntry] = {}

    def age(self, now: float) -> None:
        self._table = {
            key: entry for key, entry in self._table.items()
            if now - entry.last_seen < self.aging_seconds
        }

    def learn(self, frame: EthernetFrame, port_id: str, now: float) -> None:
        if not any(port.id == port_id for port in self.device.interfaces):
            raise ValueError(f"Unknown switch port: {port_id}")
        self.age(now)
        mac = frame.source_mac
        if mac == "00:00:00:00:00:00" or int(mac[:2], 16) & 1:
            return
        self._table[frame.vlan_id, mac] = MacEntry(port_id, now)

    def lookup(self, mac: str, now: float, vlan_id: int | None = None) -> str | None:
        self.age(now)
        entry = self._table.get((vlan_id, normalize_mac(mac)))
        return entry.port_id if entry is not None else None
