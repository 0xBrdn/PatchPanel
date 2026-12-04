from collections.abc import Iterable
from dataclasses import dataclass, replace
from ipaddress import IPv4Address, IPv4Network
from itertools import chain
from typing import Literal

from patchpanel.packets.frame import L3Payload, L4Payload
from patchpanel.packets.icmp import IcmpEchoReply, IcmpEchoRequest


@dataclass(frozen=True)
class Translation:
    local: IPv4Address
    public: IPv4Address
    kind: Literal["static", "dynamic", "pat"]
    protocol: int | None = None
    local_port: int | None = None
    public_port: int | None = None

    acl: int | None = None

    def apply(self, packet: L3Payload, *, inbound: bool) -> L3Payload:
        data = packet.payload
        port = self.local_port if inbound else self.public_port
        if port is not None:
            if isinstance(data, L4Payload):
                data = replace(data, destination_port=port) if inbound else replace(data, source_port=port)
            elif isinstance(data, (IcmpEchoRequest, IcmpEchoReply)):
                data = replace(data, identifier=port)
        if inbound:
            return replace(packet, destination_ip=self.local, payload=data)
        return replace(packet, source_ip=self.public, payload=data)


@dataclass(frozen=True)
class NatPool:
    source: IPv4Network
    addresses: tuple[IPv4Address, ...]
    overload: bool


@dataclass(frozen=True)
class AddressPool:
    first: IPv4Address
    last: IPv4Address
    network: IPv4Network

    def __post_init__(self) -> None:
        if self.first > self.last or self.first not in self.network or self.last not in self.network:
            raise ValueError("Invalid NAT pool range")

    def addresses(self) -> Iterable[IPv4Address]:
        return (IPv4Address(value) for value in range(int(self.first), int(self.last) + 1))


@dataclass(frozen=True)
class SourceRule:
    acl: int
    target: Literal["pool", "interface"]
    name: str
    overload: bool


def _port(packet: L3Payload, *, inbound: bool) -> int | None:
    data = packet.payload
    if packet.protocol in (6, 17) and isinstance(data, L4Payload):
        return data.destination_port if inbound else data.source_port
    if packet.protocol == 1 and isinstance(data, (IcmpEchoRequest, IcmpEchoReply)):
        return data.identifier
    return None


class Nat:
    def __init__(self) -> None:
        self.interfaces: dict[str, Literal["inside", "outside"]] = {}
        self.named_pools: dict[str, AddressPool] = {}
        self.source_rules: dict[int, SourceRule] = {}
        self._pools: list[NatPool] = []
        self._translations: list[Translation] = []

    @property
    def translations(self) -> tuple[Translation, ...]:
        return tuple(self._translations)

    def add_static(self, local: IPv4Address, public: IPv4Address) -> None:
        entry = Translation(local, public, "static")
        if entry in self._translations:
            return
        if any(t.local == local or t.public == public for t in self._translations):
            raise ValueError("NAT address already in use")
        self._translations.append(entry)

    def remove_static(self, local: IPv4Address, public: IPv4Address) -> None:
        entry = Translation(local, public, "static")
        if entry in self._translations:
            self._translations.remove(entry)

    def remove_rule(self, rule: SourceRule) -> None:
        if self.source_rules.get(rule.acl) == rule:
            del self.source_rules[rule.acl]
            self._translations = [t for t in self._translations if t.acl != rule.acl]

    def add_pool(self, source: IPv4Network, addresses: Iterable[IPv4Address], *, overload: bool = False) -> None:
        pool = NatPool(source, tuple(dict.fromkeys(addresses)), overload)
        if not pool.addresses:
            raise ValueError("NAT pool needs at least one address")
        if pool in self._pools:
            return
        if any(source.overlaps(other.source) for other in self._pools):
            raise ValueError("Overlapping NAT source networks")
        self._pools.append(pool)

    def release(self, local: IPv4Address) -> None:
        self._translations = [t for t in self._translations if t.local != local or t.kind == "static"]

    def inbound(self, packet: L3Payload) -> L3Payload | None:
        port = _port(packet, inbound=True)
        for t in self._translations:
            if t.public == packet.destination_ip and (t.protocol is None or (t.protocol, t.public_port) == (packet.protocol, port)):
                return t.apply(packet, inbound=True)
        if any(packet.destination_ip in pool.addresses for pool in self._pools):
            return None
        if any(pool.first <= packet.destination_ip <= pool.last for pool in self.named_pools.values()):
            return None
        return packet

    def outbound(
        self, packet: L3Payload, rule: SourceRule | None = None, interface_address: IPv4Address | None = None
    ) -> L3Payload | None:
        local = packet.source_ip
        port = _port(packet, inbound=False)
        for t in self._translations:
            if t.acl != (rule.acl if rule else None) and t.kind != "static":
                continue
            if t.local == local and (t.protocol is None or (t.protocol, t.local_port) == (packet.protocol, port)):
                return t.apply(packet, inbound=False)
        if rule is None:
            pool = next((p for p in self._pools if local in p.source), None)
            if pool is None:
                return packet
            addresses, overload = pool.addresses, pool.overload
        elif rule.target == "pool":
            addresses, overload = self.named_pools[rule.name].addresses(), rule.overload
        elif interface_address is not None:
            addresses, overload = (interface_address,), rule.overload
        else:
            return None
        for public in addresses:
            entries = [t for t in self._translations if t.public == public]
            if not overload and not entries:
                entry = Translation(local, public, "dynamic")
            elif overload and port is not None and all(t.kind == "pat" for t in entries):
                used = {t.public_port for t in entries if t.protocol == packet.protocol}
                allocated = next((p for p in chain((port,), range(1024, 65536)) if p not in used), None)
                if allocated is None:
                    continue
                entry = Translation(local, public, "pat", packet.protocol, port, allocated)
            else:
                continue
            if rule:
                entry = replace(entry, acl=rule.acl)
            self._translations.append(entry)
            return entry.apply(packet, inbound=False)
        return None
