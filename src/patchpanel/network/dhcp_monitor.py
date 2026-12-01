from collections.abc import Iterable
from dataclasses import dataclass
from ipaddress import IPv4Address
from math import isfinite

from patchpanel.core.events import PortRef
from patchpanel.packets.capture import CapturedFrame
from patchpanel.packets.dhcp import DhcpAck, DhcpDiscover, DhcpOffer, DhcpRequest
from patchpanel.packets.frame import L3Payload, L4Payload


@dataclass(frozen=True)
class UnauthorizedDhcpServer:
    ingress: PortRef
    vlan_id: int | None
    server_id: IPv4Address
    server_mac: str


@dataclass(frozen=True)
class SuspectedDhcpStarvation:
    ingress: PortRef
    vlan_id: int | None
    distinct_clients: int


class DhcpMonitor:
    def __init__(
        self, trusted_ports: Iterable[PortRef], *, client_threshold: int, window_seconds: float
    ) -> None:
        if client_threshold < 2:
            raise ValueError("DHCP client threshold must be at least two")
        if not isfinite(window_seconds) or window_seconds <= 0:
            raise ValueError("DHCP observation window must be finite and positive")
        self.trusted_ports = frozenset(trusted_ports)
        self.client_threshold = client_threshold
        self.window_seconds = window_seconds
        self._clients: dict[tuple[PortRef, int | None], dict[str, float]] = {}

    def observe(
        self, capture: CapturedFrame, now: float
    ) -> UnauthorizedDhcpServer | SuspectedDhcpStarvation | None:
        """Inspect a frame captured on ingress at simulation time now."""
        frame = capture.frame
        packet = frame.payload
        if frame.ethertype != 0x0800 or not isinstance(packet, L3Payload) or packet.protocol != 17:
            return None
        udp = packet.payload
        if not isinstance(udp, L4Payload):
            return None
        message = udp.data
        ports = (udp.source_port, udp.destination_port)
        if ports == (67, 68) and isinstance(message, (DhcpOffer, DhcpAck)):
            if capture.interface not in self.trusted_ports:
                return UnauthorizedDhcpServer(capture.interface, frame.vlan_id, message.server_id, frame.source_mac)
        if ports != (68, 67) or not isinstance(message, (DhcpDiscover, DhcpRequest)):
            return None

        clients = self._clients.setdefault((capture.interface, frame.vlan_id), {})
        cutoff = now - self.window_seconds
        for mac in [mac for mac, seen in clients.items() if seen <= cutoff]:
            del clients[mac]
        previous_count = len(clients)
        clients[message.client_mac] = now
        if previous_count < self.client_threshold <= len(clients):
            return SuspectedDhcpStarvation(capture.interface, frame.vlan_id, len(clients))
        return None
