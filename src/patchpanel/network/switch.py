from dataclasses import dataclass
from math import isfinite

from patchpanel.addresses import normalize_mac
from patchpanel.core.world import NetworkInterface, PhysicalDevice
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

    def _port(self, port_id: str) -> NetworkInterface:
        for port in self.device.interfaces:
            if port.id == port_id:
                return port
        raise ValueError(f"Unknown switch port: {port_id}")

    def learn(self, frame: EthernetFrame, port_id: str, now: float) -> None:
        self._port(port_id)
        self._learn_source(frame, port_id, now)

    def _learn_source(self, frame: EthernetFrame, port_id: str, now: float) -> None:
        self.age(now)
        mac = frame.source_mac
        if mac == "00:00:00:00:00:00" or int(mac[:2], 16) & 1:
            return
        self._table[frame.vlan_id, mac] = MacEntry(port_id, now)

    def forward(self, frame: EthernetFrame, ingress_id: str, now: float) -> tuple[str, ...]:
        """Return the egress ports for a frame received on ingress_id."""
        ingress = self._port(ingress_id)
        if not ingress.admin_up or not ingress.link_up:
            return ()

        self._learn_source(frame, ingress_id, now)
        destination = self._table.get((frame.vlan_id, frame.destination_mac))
        return tuple(
            port.id for port in self.device.interfaces
            if port.id != ingress_id and port.admin_up and port.link_up
            and (destination is None or port.id == destination.port_id)
        )

    def lookup(self, mac: str, now: float, vlan_id: int | None = None) -> str | None:
        self.age(now)
        entry = self._table.get((vlan_id, normalize_mac(mac)))
        return entry.port_id if entry is not None else None
