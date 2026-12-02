from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from enum import StrEnum
from ipaddress import IPv4Address
from math import isfinite
from time import monotonic
from types import MappingProxyType

from patchpanel.core.world import PhysicalDevice
from patchpanel.network.router import Route, Router
from patchpanel.packets.frame import L3Payload, L4Payload, TcpFlag, TcpSegment
from patchpanel.packets.icmp import IcmpEchoReply, IcmpEchoRequest


class Zone(StrEnum):
    WAN = "WAN"
    LAN = "LAN"
    DMZ = "DMZ"
    MGMT = "MGMT"


@dataclass(frozen=True)
class Endpoint:
    interface: str
    zone: Zone
    address: IPv4Address
    port: int | None


@dataclass(frozen=True)
class Flow:
    source: Endpoint
    destination: Endpoint
    protocol: int

    def reverse(self) -> Flow:
        return Flow(self.destination, self.source, self.protocol)


@dataclass(frozen=True)
class Connection:
    flow: Flow
    last_seen: float
    seen_reply: bool = False


class Firewall(Router):
    def __init__(self, device: PhysicalDevice, idle_timeout: float = 300) -> None:
        super().__init__(device)
        if not isfinite(idle_timeout) or idle_timeout <= 0:
            raise ValueError("Connection idle timeout must be finite and positive")
        self.idle_timeout = idle_timeout
        self._zones: dict[str, Zone] = {}
        self._connections: dict[Flow, Connection] = {}

    @property
    def zones(self) -> Mapping[str, Zone]:
        return MappingProxyType(self._zones)

    @property
    def connections(self) -> Mapping[Flow, Connection]:
        return MappingProxyType(self._connections)

    def set_zone(self, port_id: str, zone: Zone | None) -> None:
        self.interface_vrf(port_id)
        zone = Zone(zone) if zone is not None else None
        if self._zones.get(port_id) == zone:
            return
        if zone is None:
            self._zones.pop(port_id)
        else:
            self._zones[port_id] = zone
        for flow in tuple(self._connections):
            if port_id in (flow.source.interface, flow.destination.interface):
                del self._connections[flow]

    def expire(self, now: float) -> None:
        if not isfinite(now):
            raise ValueError("Simulation time must be finite")
        for flow, entry in tuple(self._connections.items()):
            if now - entry.last_seen >= self.idle_timeout:
                del self._connections[flow]

    def forward(
        self, packet: L3Payload, ingress_id: str | None = None, *, now: float | None = None
    ) -> tuple[Route, L3Payload] | None:
        forwarded = super().forward(packet, ingress_id)
        if forwarded is not None and ingress_id is not None:
            route, _ = forwarded
            self.track(packet, ingress_id, route.port_id, monotonic() if now is None else now)
        return forwarded

    def _flow(self, packet: L3Payload, ingress: str, egress: str) -> Flow | None:
        if ingress not in self._zones or egress not in self._zones:
            return None
        payload = packet.payload
        if packet.protocol in (6, 17) and isinstance(payload, L4Payload):
            source_port, destination_port = payload.source_port, payload.destination_port
        elif packet.protocol == 1 and isinstance(payload, IcmpEchoRequest):
            source_port, destination_port = payload.identifier, None
        elif packet.protocol == 1 and isinstance(payload, IcmpEchoReply):
            source_port, destination_port = None, payload.identifier
        else:
            return None
        source = Endpoint(ingress, self._zones[ingress], packet.source_ip, source_port)
        destination = Endpoint(egress, self._zones[egress], packet.destination_ip, destination_port)
        return Flow(source, destination, packet.protocol)

    def lookup_connection(self, packet: L3Payload, ingress: str, egress: str, now: float) -> Connection | None:
        self.expire(now)
        flow = self._flow(packet, ingress, egress)
        if flow is None:
            return None
        return self._connections.get(flow) or self._connections.get(flow.reverse())

    def track(self, packet: L3Payload, ingress: str, egress: str, now: float) -> Connection | None:
        """Record an admitted packet and retain the original flow direction."""
        self.expire(now)
        flow = self._flow(packet, ingress, egress)
        if flow is None:
            return None
        entry = self._connections.get(flow) or self._connections.get(flow.reverse())
        if isinstance(packet.payload, TcpSegment) and packet.payload.flags & TcpFlag.RST:
            if entry is not None:
                del self._connections[entry.flow]
            return None
        if entry is None:
            if isinstance(packet.payload, IcmpEchoReply):
                return None
            entry = Connection(flow, now)
        else:
            entry = replace(
                entry, last_seen=max(entry.last_seen, now), seen_reply=entry.seen_reply or flow != entry.flow
            )
        self._connections[entry.flow] = entry
        return entry
