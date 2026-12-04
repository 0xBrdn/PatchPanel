from collections import deque
from collections.abc import Collection
from dataclasses import dataclass
from ipaddress import IPv4Address

from patchpanel.packets.dhcp import DhcpAck, DhcpMessage, DhcpOffer, DhcpRequest
from patchpanel.packets.frame import EthernetFrame, L3Payload, L4Payload


@dataclass(frozen=True)
class DhcpBinding:
    vlan_id: int
    port_id: str
    mac: str
    address: IPv4Address
    expires_at: float


@dataclass(frozen=True)
class _PendingRequest:
    port_id: str
    message: DhcpRequest
    expires_at: float


class DhcpSnooping:
    def __init__(self) -> None:
        self.enabled = False
        self.vlans: set[int] = set()
        self.trusted_ports: set[str] = set()
        self._limits: dict[str, int] = {}
        self._arrivals: dict[str, deque[float]] = {}
        self._pending: dict[tuple[int, str], _PendingRequest] = {}
        self._bindings: dict[tuple[int, str], DhcpBinding] = {}

    def rate_limit(self, port_id: str) -> int | None:
        return self._limits.get(port_id)

    def set_rate_limit(self, port_id: str, packets_per_second: int | None) -> None:
        if packets_per_second is None:
            self._limits.pop(port_id, None)
        elif type(packets_per_second) is not int or packets_per_second < 1:
            raise ValueError("DHCP rate limit must be a positive integer")
        else:
            self._limits[port_id] = packets_per_second
        self._arrivals.pop(port_id, None)

    def bindings(self, now: float | None = None) -> tuple[DhcpBinding, ...]:
        if now is not None:
            self._expire(now)
        return tuple(self._bindings.values())

    def _expire(self, now: float) -> None:
        for table in (self._bindings, self._pending):
            for key in [key for key, entry in table.items() if entry.expires_at <= now]:
                del table[key]

    def forget_port(self, port_id: str) -> None:
        for table in (self._bindings, self._pending):
            for key in [key for key, entry in table.items() if entry.port_id == port_id]:
                del table[key]

    def message(self, frame: EthernetFrame, vlan_id: int) -> DhcpMessage | None:
        if not self.enabled or vlan_id not in self.vlans or frame.ethertype != 0x0800:
            return None
        ip = frame.payload
        if not isinstance(ip, L3Payload) or ip.protocol != 17 or not isinstance(ip.payload, L4Payload):
            return None
        udp = ip.payload
        if isinstance(udp.data, DhcpMessage) and (udp.source_port, udp.destination_port) in ((68, 67), (67, 68)):
            return udp.data
        return None

    def allows(self, message: DhcpMessage, port_id: str, source_mac: str, now: float) -> bool:
        if port_id in self._limits:
            arrivals = self._arrivals.setdefault(port_id, deque())
            while arrivals and arrivals[0] <= now - 1:
                arrivals.popleft()
            if len(arrivals) >= self._limits[port_id]:
                return False
            arrivals.append(now)
        if port_id in self.trusted_ports:
            return True
        return not isinstance(message, (DhcpOffer, DhcpAck)) and message.client_mac == source_mac

    def forwarded(
        self, message: DhcpMessage, vlan_id: int, ingress: str, egress: Collection[str], now: float
    ) -> None:
        self._expire(now)
        key = vlan_id, message.client_mac
        if isinstance(message, DhcpRequest) and ingress not in self.trusted_ports and egress:
            self._pending[key] = _PendingRequest(ingress, message, now + 60)
        elif isinstance(message, DhcpAck) and ingress in self.trusted_ports:
            pending = self._pending.get(key)
            if pending is None or pending.port_id not in egress:
                return
            request = pending.message
            if (request.transaction_id, request.server_id, request.requested_ip) != (
                message.transaction_id, message.server_id, message.client_ip
            ):
                return
            del self._pending[key]
            self._bindings[key] = DhcpBinding(
                vlan_id, pending.port_id, message.client_mac, message.client_ip, now + message.lease_seconds
            )
