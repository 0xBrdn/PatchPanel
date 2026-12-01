from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from ipaddress import IPv4Address
from types import MappingProxyType

from patchpanel.addresses import normalize_mac
from patchpanel.packets.dhcp import DhcpAck, DhcpDiscover, DhcpOffer, DhcpRequest
from patchpanel.packets.frame import EthernetFrame, L3Payload, L4Payload, UdpDatagram


_BROADCAST_MAC = "ff:ff:ff:ff:ff:ff"
_BROADCAST_IP = IPv4Address("255.255.255.255")


@dataclass(frozen=True)
class Lease:
    address: IPv4Address
    transaction_id: int
    expires_at: float


class DhcpServer:
    def __init__(
        self,
        address: IPv4Address,
        mac: str,
        pool: Iterable[IPv4Address],
        *,
        lease_seconds: int = 3600,
        gateway: IPv4Address | None = None,
        dns_servers: Iterable[IPv4Address] = (),
    ) -> None:
        if not 1 <= lease_seconds <= 0xFFFFFFFF:
            raise ValueError("DHCP lease time must be between 1 and 4294967295 seconds")
        self.address = address
        self.mac = normalize_mac(mac)
        self.gateway = gateway
        self.dns_servers = tuple(dns_servers)
        reserved = {address, gateway, *self.dns_servers}
        self.pool = tuple(ip for ip in dict.fromkeys(pool) if ip not in reserved)
        self.lease_seconds = lease_seconds
        self._offers: dict[str, Lease] = {}
        self._leases: dict[str, Lease] = {}

    def expire(self, now: float) -> None:
        for table in (self._offers, self._leases):
            for mac in [mac for mac, lease in table.items() if lease.expires_at <= now]:
                del table[mac]

    def leases(self, now: float) -> Mapping[str, Lease]:
        self.expire(now)
        return MappingProxyType(self._leases)

    def _select_address(self, mac: str) -> IPv4Address | None:
        existing = self._leases.get(mac) or self._offers.get(mac)
        if existing:
            return existing.address
        used = {lease.address for table in (self._leases, self._offers) for lease in table.values()}
        return next((ip for ip in self.pool if ip not in used), None)

    def receive(self, frame: EthernetFrame, now: float) -> EthernetFrame | None:
        packet = frame.payload
        if frame.ethertype != 0x0800 or frame.destination_mac not in (self.mac, _BROADCAST_MAC):
            return None
        if not isinstance(packet, L3Payload) or packet.destination_ip not in (self.address, _BROADCAST_IP):
            return None
        udp = packet.payload
        if packet.protocol != 17 or not isinstance(udp, L4Payload) or (udp.source_port, udp.destination_port) != (68, 67):
            return None
        message = udp.data
        if not isinstance(message, (DhcpDiscover, DhcpRequest)) or message.client_mac != frame.source_mac:
            return None

        self.expire(now)
        mac, xid = message.client_mac, message.transaction_id
        if isinstance(message, DhcpDiscover):
            ip = self._select_address(mac)
            if ip is None:
                return None
            self._offers[mac] = Lease(ip, xid, now + 60)
            reply_type = DhcpOffer
        else:
            reservation = self._offers.get(mac) or self._leases.get(mac)
            if reservation is None or reservation.transaction_id != xid:
                return None
            if message.server_id != self.address:
                self._offers.pop(mac, None)
                return None
            ip = reservation.address
            if message.requested_ip != ip:
                return None
            self._leases[mac] = Lease(ip, xid, now + self.lease_seconds)
            self._offers.pop(mac, None)
            reply_type = DhcpAck
        reply = reply_type(xid, mac, self.address, ip, self.lease_seconds, self.gateway, self.dns_servers)
        payload = L3Payload(self.address, _BROADCAST_IP, 17, UdpDatagram(67, 68, reply))
        return EthernetFrame(self.mac, _BROADCAST_MAC, 0x0800, payload)
