from __future__ import annotations

from dataclasses import dataclass, field, replace
from ipaddress import IPv4Address
from secrets import randbelow
from typing import TYPE_CHECKING

from patchpanel.network.acl import AclAction
from patchpanel.packets.frame import L3Payload, L4Payload
from patchpanel.packets.ipsec import ESP_PROTOCOL, EspSummary

if TYPE_CHECKING:
    from patchpanel.network.router import Router


@dataclass
class IkePolicy:
    encryption: str = "aes"
    hash_algorithm: str = "sha256"
    group: int = 14


@dataclass
class CryptoMap:
    peer: IPv4Address | None = None
    transform: str | None = None
    acl: int | None = None


@dataclass(eq=False)
class Tunnel:
    local: IPv4Address
    peer: IPv4Address
    transform: tuple[str, str]
    client_address: IPv4Address | None = None
    spi: int = field(default_factory=lambda: 256 + randbelow(2**32 - 256))
    active: bool = True
    _sent: dict[IPv4Address, int] = field(default_factory=dict, repr=False)
    _received: dict[IPv4Address, int] = field(default_factory=dict, repr=False)

    def wrap(self, sender: IPv4Address, packet: L3Payload) -> L3Payload | None:
        if not self.active or sender not in (self.local, self.peer):
            return None
        if self.client_address and (
            packet.source_ip if sender == self.peer else packet.destination_ip
        ) != self.client_address:
            return None
        sequence = self._sent.get(sender, 0) + 1
        if sequence > 0xFFFFFFFF:
            self.active = False
            return None
        self._sent[sender] = sequence
        esp = EspSummary(self.spi, sequence, inner=packet)
        return L3Payload(sender, self.peer if sender == self.local else self.local, ESP_PROTOCOL, esp)

    def unwrap(self, receiver: IPv4Address, packet: L3Payload) -> L3Payload | None:
        esp = packet.payload
        sender = packet.source_ip
        if (not self.active or receiver not in (self.local, self.peer) or packet.destination_ip != receiver
                or sender != (self.peer if receiver == self.local else self.local)
                or not isinstance(esp, EspSummary) or esp.spi != self.spi or esp.inner is None
                or not self._received.get(sender, 0) < esp.sequence <= self._sent.get(sender, 0)):
            return None
        if self.client_address and (
            esp.inner.source_ip if sender == self.peer else esp.inner.destination_ip
        ) != self.client_address:
            return None
        self._received[sender] = esp.sequence
        return esp.inner


class VpnGateway:
    def __init__(self, router: Router) -> None:
        self.router = router
        self.peer_keys: dict[IPv4Address, bytes] = {}
        self.policies: dict[int, IkePolicy] = {}
        self.transforms: dict[str, tuple[str, str]] = {}
        self.maps: dict[tuple[str, int], CryptoMap] = {}
        self.interfaces: dict[str, str] = {}
        self.sessions: dict[IPv4Address, Tunnel] = {}
        self.pool_name = "VPN"
        self.client_pool: tuple[IPv4Address, IPv4Address] | None = None

    def entries(self, port: str) -> list[CryptoMap]:
        return [entry for (name, _), entry in sorted(self.maps.items()) if name == self.interfaces.get(port)]

    def establish(self, port: str, other: VpnGateway, other_port: str) -> Tunnel | None:
        left = self.router.addresses.get(port)
        right = other.router.addresses.get(other_port)
        if not left or not right or left.ip == right.ip or not any(p in other.policies.values() for p in self.policies.values()):
            return None
        if not self.peer_keys.get(right.ip) or self.peer_keys[right.ip] != other.peer_keys.get(left.ip):
            return None
        for entry in self.entries(port):
            if entry.peer != right.ip or entry.acl not in self.router.access_lists:
                continue
            transform = self.transforms.get(entry.transform)
            if transform and any(e.peer == left.ip and e.acl in other.router.access_lists
                                 and other.transforms.get(e.transform) == transform for e in other.entries(other_port)):
                self.disconnect(right.ip)
                other.disconnect(left.ip)
                tunnel = Tunnel(left.ip, right.ip, transform)
                self.sessions[right.ip] = other.sessions[left.ip] = tunnel
                return tunnel
        return None

    def remote_login(self, port: str, peer: IPv4Address, username: str, password: str) -> Tunnel | None:
        local = self.router.addresses.get(port)
        user = self.router.management.vty.users.get(username)
        if not local or not self.client_pool or not self.policies or not user or not user.matches(password):
            return None
        transform = next((self.transforms[e.transform] for e in self.entries(port)
                          if e.peer is None and e.transform in self.transforms), None)
        if transform is None or peer == local.ip or (peer in self.sessions and self.sessions[peer].active):
            return None
        first, last = self.client_pool
        used = {s.client_address for s in self.sessions.values() if s.active}
        for value in range(int(first), int(last) + 1):
            address = IPv4Address(value)
            if address not in used:
                tunnel = Tunnel(local.ip, peer, transform, address)
                self.sessions[peer] = tunnel
                return tunnel
        return None

    def disconnect(self, peer: IPv4Address) -> None:
        if tunnel := self.sessions.pop(peer, None):
            tunnel.active = False

    def inbound(self, port: str, packet: L3Payload) -> L3Payload | None:
        local = self.router.addresses.get(port)
        tunnel = self.sessions.get(packet.source_ip)
        if not local or not tunnel:
            return None
        inner = tunnel.unwrap(local.ip, packet)
        if inner is None:
            return None
        if tunnel.client_address:
            return inner
        reverse = L3Payload(inner.destination_ip, inner.source_ip, inner.protocol, inner.payload)
        if isinstance(inner.payload, L4Payload):
            reverse = replace(reverse, payload=replace(inner.payload, source_port=inner.payload.destination_port,
                                                       destination_port=inner.payload.source_port))
        for entry in self.entries(port):
            acl = self.router.access_lists.get(entry.acl)
            if entry.peer == packet.source_ip and acl and acl.evaluate(reverse) == AclAction.PERMIT:
                return inner
        return None

    def outbound(self, port: str, packet: L3Payload) -> L3Payload | None:
        if port not in self.interfaces:
            return packet
        address = self.router.addresses.get(port)
        for tunnel in self.sessions.values():
            if tunnel.client_address == packet.destination_ip and tunnel.active and address:
                return tunnel.wrap(address.ip, packet)
        for entry in self.entries(port):
            acl = self.router.access_lists.get(entry.acl)
            if entry.peer and acl and acl.evaluate(packet) == AclAction.PERMIT:
                tunnel = self.sessions.get(entry.peer)
                return tunnel.wrap(address.ip, packet) if tunnel and address else None
        return packet
