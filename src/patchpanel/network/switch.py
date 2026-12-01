from collections.abc import Mapping
from dataclasses import dataclass, replace
from math import isfinite
from types import MappingProxyType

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
        self._table: dict[tuple[int, str], MacEntry] = {}
        self._vlans = {1: "default"}
        self._access_vlans: dict[str, int] = {}

    @property
    def vlans(self) -> Mapping[int, str]:
        return MappingProxyType(self._vlans)

    def add_vlan(self, vlan_id: int, name: str) -> None:
        if not 1 <= vlan_id <= 4094:
            raise ValueError("VLAN ID must be between 1 and 4094")
        self._vlans[vlan_id] = name

    def set_access_vlan(self, port_id: str, vlan_id: int) -> None:
        self._port(port_id)
        if vlan_id not in self._vlans:
            raise ValueError(f"Unknown VLAN: {vlan_id}")
        if self._access_vlans.get(port_id, 1) != vlan_id:
            self._table = {key: entry for key, entry in self._table.items() if entry.port_id != port_id}
            self._access_vlans[port_id] = vlan_id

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
        vlan_id = frame.vlan_id or self._access_vlans.get(port_id, 1)
        self._learn_source(frame, port_id, now, vlan_id)

    def _learn_source(self, frame: EthernetFrame, port_id: str, now: float, vlan_id: int) -> None:
        self.age(now)
        mac = frame.source_mac
        if mac == "00:00:00:00:00:00" or int(mac[:2], 16) & 1:
            return
        self._table[vlan_id, mac] = MacEntry(port_id, now)

    def forward(self, frame: EthernetFrame, ingress_id: str, now: float) -> tuple[str, ...]:
        """Return the egress ports for a frame received on ingress_id."""
        return tuple(self.forward_frames(frame, ingress_id, now))

    def forward_frames(self, frame: EthernetFrame, ingress_id: str, now: float) -> dict[str, EthernetFrame]:
        ingress = self._port(ingress_id)
        if not ingress.admin_up or not ingress.link_up or frame.vlan_id not in (None, 0):
            return {}

        vlan_id = self._access_vlans.get(ingress_id, 1)
        self._learn_source(frame, ingress_id, now, vlan_id)
        destination = self._table.get((vlan_id, frame.destination_mac))
        untagged = frame if frame.vlan_id is None else replace(frame, vlan_id=None)
        return {
            port.id: untagged for port in self.device.interfaces
            if port.id != ingress_id and port.admin_up and port.link_up
            and self._access_vlans.get(port.id, 1) == vlan_id
            and (destination is None or port.id == destination.port_id)
        }

    def lookup(self, mac: str, now: float, vlan_id: int | None = None) -> str | None:
        self.age(now)
        entry = self._table.get((1 if vlan_id is None else vlan_id, normalize_mac(mac)))
        return entry.port_id if entry is not None else None
