from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from enum import StrEnum
from math import isfinite
from types import MappingProxyType

from patchpanel.addresses import normalize_mac
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.port_security import PortSecurity
from patchpanel.packets.frame import EthernetFrame


@dataclass(frozen=True)
class MacEntry:
    port_id: str
    last_seen: float


@dataclass(frozen=True)
class PortVlans:
    trunk: bool = False
    access_vlan: int = 1
    native_vlan: int = 1
    trunk_allowed: frozenset[int] | None = None

    @property
    def untagged_vlan(self) -> int:
        return self.native_vlan if self.trunk else self.access_vlan

    def carries(self, vlan_id: int) -> bool:
        if self.trunk:
            return self.trunk_allowed is None or vlan_id in self.trunk_allowed
        return vlan_id == self.access_vlan


_DEFAULT_ACCESS = PortVlans()
_DEFAULT_SECURITY = PortSecurity()


class StpState(StrEnum):
    FORWARDING = "forwarding"
    BLOCKING = "blocking"


class Switch:
    def __init__(self, device: PhysicalDevice, aging_seconds: float = 300) -> None:
        if not isfinite(aging_seconds) or aging_seconds <= 0:
            raise ValueError("MAC aging time must be finite and positive")
        self.startup_config: str | None = None
        self.device = device
        self.aging_seconds = aging_seconds
        self._table: dict[tuple[int, str], MacEntry] = {}
        self._vlans = {1: "default"}
        self._port_vlans: dict[str, PortVlans] = {}
        self._port_security: dict[str, PortSecurity] = {}
        self._blocked_ports: set[str] = set()

    @property
    def vlans(self) -> Mapping[int, str]:
        return MappingProxyType(self._vlans)

    @property
    def mac_table(self) -> Mapping[tuple[int, str], MacEntry]:
        return MappingProxyType(self._table)

    def add_vlan(self, vlan_id: int, name: str) -> None:
        if not 1 <= vlan_id <= 4094:
            raise ValueError("VLAN ID must be between 1 and 4094")
        self._vlans[vlan_id] = name

    def port_vlans(self, port_id: str) -> PortVlans:
        self._port(port_id)
        return self._port_vlans.get(port_id, _DEFAULT_ACCESS)

    def port_security(self, port_id: str) -> PortSecurity:
        self._port(port_id)
        return self._port_security.get(port_id, _DEFAULT_SECURITY)

    def set_port_security(self, port_id: str, config: PortSecurity) -> None:
        self._port(port_id)
        self._port_security[port_id] = config

    def access_vlan(self, port_id: str) -> int | None:
        """Return the port's access VLAN, or None for a trunk."""
        config = self.port_vlans(port_id)
        return None if config.trunk else config.access_vlan

    def set_access_vlan(self, port_id: str, vlan_id: int) -> None:
        self._port(port_id)
        if vlan_id not in self._vlans:
            raise ValueError(f"Unknown VLAN: {vlan_id}")
        config = self._port_vlans.get(port_id, _DEFAULT_ACCESS)
        self._set_port_vlans(port_id, replace(config, trunk=False, access_vlan=vlan_id))

    def set_trunk_mode(self, port_id: str, enabled: bool) -> None:
        self._port(port_id)
        config = self._port_vlans.get(port_id, _DEFAULT_ACCESS)
        self._set_port_vlans(port_id, replace(config, trunk=enabled))

    def set_trunk_allowed(self, port_id: str, vlans: frozenset[int] | None) -> None:
        self._port(port_id)
        if vlans is not None and (unknown := vlans - self._vlans.keys()):
            raise ValueError(f"Unknown VLAN: {min(unknown)}")
        config = self._port_vlans.get(port_id, _DEFAULT_ACCESS)
        self._set_port_vlans(port_id, replace(config, trunk_allowed=vlans))

    def set_trunk(self, port_id: str, allowed_vlans: Iterable[int], native_vlan: int = 1) -> None:
        self._port(port_id)
        allowed = frozenset(allowed_vlans)
        unknown = (allowed | {native_vlan}) - self._vlans.keys()
        if unknown:
            raise ValueError(f"Unknown VLAN: {min(unknown)}")
        config = self._port_vlans.get(port_id, _DEFAULT_ACCESS)
        self._set_port_vlans(port_id, replace(config, trunk=True, native_vlan=native_vlan, trunk_allowed=allowed))

    def _set_port_vlans(self, port_id: str, config: PortVlans) -> None:
        old = self._port_vlans.get(port_id, _DEFAULT_ACCESS)
        if old != config:
            if old.trunk or config.trunk or old.access_vlan != config.access_vlan:
                self._forget_port(port_id)
            self._port_vlans[port_id] = config

    def _forget_port(self, port_id: str) -> None:
        self._table = {key: entry for key, entry in self._table.items() if entry.port_id != port_id}

    def stp_state(self, port_id: str) -> StpState:
        self._port(port_id)
        return StpState.BLOCKING if port_id in self._blocked_ports else StpState.FORWARDING

    def set_stp_state(self, port_id: str, state: StpState) -> None:
        self._port(port_id)
        if StpState(state) is StpState.BLOCKING:
            self._blocked_ports.add(port_id)
            self._forget_port(port_id)
        else:
            self._blocked_ports.discard(port_id)

    def _can_forward(self, port: NetworkInterface) -> bool:
        return port.admin_up and port.link_up and port.id not in self._blocked_ports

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
        if port_id in self._blocked_ports:
            return
        config = self._port_vlans.get(port_id, _DEFAULT_ACCESS)
        vlan_id = frame.vlan_id or config.untagged_vlan
        if config.trunk and (vlan_id not in self._vlans or not config.carries(vlan_id)):
            return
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
        config = self._port_vlans.get(ingress_id, _DEFAULT_ACCESS)
        if not self._can_forward(ingress):
            return {}
        if frame.vlan_id and not config.trunk:
            return {}
        vlan_id = frame.vlan_id or config.untagged_vlan
        if vlan_id not in self._vlans or not config.carries(vlan_id):
            return {}
        self._learn_source(frame, ingress_id, now, vlan_id)
        destination = self._table.get((vlan_id, frame.destination_mac))
        outgoing = {}
        for port in self.device.interfaces:
            if port.id == ingress_id or not self._can_forward(port):
                continue
            if destination is not None and port.id != destination.port_id:
                continue
            egress = self._port_vlans.get(port.id, _DEFAULT_ACCESS)
            if egress.carries(vlan_id):
                tag = None if vlan_id == egress.untagged_vlan else vlan_id
                outgoing[port.id] = frame if tag == frame.vlan_id else replace(frame, vlan_id=tag)
        return outgoing

    def lookup(self, mac: str, now: float, vlan_id: int | None = None) -> str | None:
        self.age(now)
        entry = self._table.get((1 if vlan_id is None else vlan_id, normalize_mac(mac)))
        return entry.port_id if entry is not None else None
