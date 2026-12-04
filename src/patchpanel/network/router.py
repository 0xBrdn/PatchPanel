from __future__ import annotations

from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass, replace
from ipaddress import IPv4Address, IPv4Interface, IPv4Network
from types import MappingProxyType
from typing import Literal

from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.bgp import Bgp, BgpPath
from patchpanel.packets.bgp import BgpUpdate
from patchpanel.network.nat import Nat
from patchpanel.network.vpn import VpnGateway
from patchpanel.packets.ipsec import EspSummary
from patchpanel.network.management import ManagementAgent
from patchpanel.network.acl import AclAction, IPv4Acl
from patchpanel.packets.frame import EthernetFrame, L3Payload, UdpDatagram


@dataclass(frozen=True)
class Subinterface:
    parent_id: str
    vlan_id: int


@dataclass(frozen=True)
class Route:
    network: IPv4Network
    port_id: str
    next_hop: IPv4Address


class Router:
    def __init__(self, device: PhysicalDevice) -> None:
        self.device = device
        self.nat = Nat()
        self.vpn = VpnGateway(self)
        self.management = ManagementAgent(device)
        self.bgp: Bgp | None = None
        self._addresses: dict[str, IPv4Interface] = {}
        self._subinterfaces: dict[str, Subinterface] = {}
        self._port_vrfs: dict[str, str] = {}
        self.vrfs: set[str] = set()
        self.access_lists: dict[int, IPv4Acl] = {}
        self.access_groups: dict[tuple[str, Literal["in", "out"]], int] = {}
        self.ospf_process: int | None = None
        self.ospf_networks: set[IPv4Network] = set()
        self._interface_acls: dict[tuple[str, Literal["in", "out"]], IPv4Acl] = {}
        self._static_routes: dict[str | None, dict[IPv4Network, IPv4Address]] = {None: {}}
        self.ospf_area: IPv4Address | None = None
        self._ospf_links: set[tuple[str, Router, str]] = set()

    def _ospf_enabled(self, address: IPv4Address) -> bool:
        return self.ospf_process is None or any(address in network for network in self.ospf_networks)

    def set_ospf_area(self, area: IPv4Address | str | int | None) -> None:
        self.ospf_area = None if area is None else IPv4Address(area)

    def connect_ospf(self, port_id: str, peer: Router, peer_port: str) -> None:
        """Declare two interfaces on the same simulated link."""
        if self is peer:
            raise ValueError("An OSPF link requires two routers")
        for router, port in ((self, port_id), (peer, peer_port)):
            if port not in router._subinterfaces:
                router._physical_port(port)
        self._ospf_links.add((port_id, peer, peer_port))
        peer._ospf_links.add((peer_port, self, port_id))

    def disconnect_ospf(self, port_id: str, peer: Router, peer_port: str) -> None:
        self._ospf_links.discard((port_id, peer, peer_port))
        peer._ospf_links.discard((peer_port, self, port_id))

    @property
    def ospf_neighbors(self) -> tuple[tuple[str, Router, IPv4Address], ...]:
        return tuple((port, peer, ip) for port, peer, ip, _ in self._neighbors_in(None))

    def _neighbors_in(self, vrf: str | None) -> list[tuple[str, Router, IPv4Address, str | None]]:
        if self.ospf_area is None:
            return []
        connected = self.connected_routes_in(vrf)
        neighbors = []
        for port_id, peer, peer_port in self._ospf_links:
            local = self._addresses.get(port_id)
            remote = peer._addresses.get(peer_port)
            if peer.ospf_area != self.ospf_area or local is None or remote is None:
                continue
            if not self._ospf_enabled(local.ip) or not peer._ospf_enabled(remote.ip):
                continue
            if local.network != remote.network or local.ip == remote.ip:
                continue
            peer_vrf = peer._port_vrfs.get(peer_port)
            peer_connected = peer.connected_routes_in(peer_vrf)
            if connected.get(local.network) == port_id and peer_connected.get(remote.network) == peer_port:
                neighbors.append((port_id, peer, remote.ip, peer_vrf))
        return sorted(neighbors, key=lambda neighbor: (neighbor[0], neighbor[2], neighbor[1].device.id))

    @property
    def ospf_routes(self) -> dict[IPv4Network, Route]:
        return self.ospf_routes_in(None)

    def ospf_routes_in(self, vrf: str | None) -> dict[IPv4Network, Route]:
        """Compute unit-cost paths from the current single-area link state."""
        local = self.connected_routes_in(vrf)
        routes: dict[IPv4Network, Route] = {}
        pending = deque(self._neighbors_in(vrf))
        visited = {(self, vrf)}
        while pending:
            port_id, peer, next_hop, peer_vrf = pending.popleft()
            if (peer, peer_vrf) in visited:
                continue
            visited.add((peer, peer_vrf))
            for network, interface in peer.connected_routes_in(peer_vrf).items():
                if not peer._ospf_enabled(peer._addresses[interface].ip):
                    continue
                if network not in local and network not in routes:
                    routes[network] = Route(network, port_id, next_hop)
            for _, neighbor, _, neighbor_vrf in peer._neighbors_in(peer_vrf):
                if (neighbor, neighbor_vrf) not in visited:
                    pending.append((port_id, neighbor, next_hop, neighbor_vrf))
        return routes

    @property
    def static_routes(self) -> Mapping[IPv4Network, IPv4Address]:
        return self.static_routes_in(None)

    def static_routes_in(self, vrf: str | None) -> Mapping[IPv4Network, IPv4Address]:
        return MappingProxyType(self._static_routes.get(vrf, {}))

    def set_static_route(
        self, network: IPv4Network | str, next_hop: IPv4Address | str | None, *, vrf: str | None = None
    ) -> None:
        prefix = IPv4Network(network)
        if next_hop is None:
            self._static_routes.get(vrf, {}).pop(prefix, None)
        else:
            self._static_routes.setdefault(vrf, {})[prefix] = IPv4Address(next_hop)

    def _bgp_ports(self, connected: Mapping[IPv4Network, str]) -> dict[IPv4Address, str]:
        if self.bgp is None:
            return {}
        return {peer: port for peer in self.bgp.neighbors for network, port in connected.items()
                if peer in network and peer != self._addresses[port].ip}

    def bgp_updates(self, peer: IPv4Address) -> tuple[BgpUpdate, ...]:
        if self.bgp is None:
            return ()
        connected = self.connected_routes
        ports = self._bgp_ports(connected)
        if peer not in ports:
            return ()
        return self.bgp.updates(peer, self._addresses[ports[peer]].ip, self.bgp_origin_candidates(), ports)

    def bgp_origin_candidates(self) -> set[IPv4Network]:
        connected = self.connected_routes
        installed = connected.keys() | self.ospf_routes.keys()
        installed.update(prefix for prefix, hop in self.static_routes.items()
                         if any(hop in net and hop != self._addresses[port].ip for net, port in connected.items()))
        return installed

    def bgp_paths(self) -> dict[IPv4Network, BgpPath]:
        return self.bgp.best_paths(self._bgp_ports(self.connected_routes)) if self.bgp else {}

    def lookup(self, destination: IPv4Address | str, *, vrf: str | None = None) -> Route | None:
        """Select the longest active prefix, preferring connected routes on a tie."""
        address = IPv4Address(destination)
        connected = self.connected_routes_in(vrf)
        learned = self.ospf_routes_in(vrf)
        static = self.static_routes_in(vrf)
        ports = self._bgp_ports(connected) if vrf is None else {}
        external = self.bgp.best_paths(ports) if self.bgp and ports else {}
        networks = connected.keys() | static.keys() | learned.keys() | external.keys()
        prefixes = (network for network in networks if address in network)
        for network in sorted(prefixes, key=lambda prefix: prefix.prefixlen, reverse=True):
            if network in connected:
                return Route(network, connected[network], address)
            gateway = static.get(network)
            if gateway is not None:
                for subnet, port_id in connected.items():
                    if gateway in subnet and gateway != self._addresses[port_id].ip:
                        return Route(network, port_id, gateway)
            if network in external:
                hop = external[network].next_hop
                return Route(network, ports[hop], hop)
            if network in learned:
                return learned[network]
        return None

    def bound_acl(self, port_id: str, direction: Literal["in", "out"]) -> IPv4Acl | int | None:
        key = (port_id, direction)
        return self.access_groups[key] if key in self.access_groups else self._interface_acls.get(key)

    def bind_acl(self, port_id: str, direction: Literal["in", "out"], acl: IPv4Acl | int | None) -> None:
        if port_id not in self._subinterfaces:
            self._physical_port(port_id)
        if direction not in ("in", "out"):
            raise ValueError("ACL direction must be 'in' or 'out'")
        key = (port_id, direction)
        self.access_groups.pop(key, None)
        self._interface_acls.pop(key, None)
        if isinstance(acl, int):
            self.access_groups[key] = acl
        elif acl is not None:
            self._interface_acls[key] = acl

    def _permits(self, port_id: str, direction: Literal["in", "out"], packet: L3Payload) -> bool:
        key = (port_id, direction)
        acl = self.access_lists.get(self.access_groups[key]) if key in self.access_groups else self._interface_acls.get(key)
        return acl is None or acl.evaluate(packet) is AclAction.PERMIT

    def forward(self, packet: L3Payload, ingress_id: str | None = None) -> tuple[Route, L3Payload] | None:
        vrf = self.interface_vrf(ingress_id) if ingress_id is not None else None
        multicast = packet.destination_ip.is_multicast or int(packet.destination_ip) == 0xFFFFFFFF
        if ingress_id is not None:
            parent = self._subinterfaces.get(ingress_id)
            self.management.count(parent.parent_id if parent else ingress_id, inbound=True, multicast=multicast)
        if ingress_id is not None and not self._permits(ingress_id, "in", packet):
            return None
        if ingress_id in self.vpn.interfaces and isinstance(packet.payload, EspSummary):
            address = self._addresses.get(ingress_id)
            if address and packet.destination_ip == address.ip:
                inner = self.vpn.inbound(ingress_id, packet)
                if inner is None:
                    return None
                packet = inner
        ingress_role = self.nat.interfaces.get(ingress_id) if ingress_id is not None else None
        original = packet
        if ingress_role == "outside":
            packet = self.nat.inbound(packet)
            if packet is None:
                return None
        if any(
            packet.destination_ip == address.ip and self._port_vrfs.get(port) == vrf
            for port, address in self._addresses.items()
        ):
            if isinstance(packet.payload, UdpDatagram):
                self.management.receive(packet.source_ip, packet.payload)
            return None
        if packet.ttl <= 1:
            return None
        target = next((t.peer for t in self.vpn.sessions.values() if t.active and t.client_address == packet.destination_ip),
                      packet.destination_ip)
        route = self.lookup(target, vrf=vrf)
        if route is None:
            return None
        egress_role = self.nat.interfaces.get(route.port_id)
        if packet is not original and egress_role != "inside":
            return None
        if ingress_role == "inside" and egress_role == "outside":
            rule = next((r for r in self.nat.source_rules.values() if r.acl in self.access_lists
                         and self.access_lists[r.acl].evaluate(packet) == AclAction.PERMIT), None)
            address = self._addresses.get(rule.name) if rule and rule.target == "interface" else None
            packet = self.nat.outbound(packet, rule, address.ip if address else None)
            if packet is None:
                return None
        if not self._permits(route.port_id, "out", packet):
            return None
        parent = self._subinterfaces.get(route.port_id)
        self.management.count(parent.parent_id if parent else route.port_id, inbound=False, multicast=multicast)
        forwarded = replace(packet, ttl=packet.ttl - 1)
        outer = self.vpn.outbound(route.port_id, forwarded)
        if outer is None:
            return None
        if outer is not forwarded:
            route = self.lookup(outer.destination_ip, vrf=vrf)
            if route is None:
                return None
        return route, outer

    def _physical_port(self, port_id: str) -> NetworkInterface:
        for port in self.device.interfaces:
            if port.id == port_id:
                return port
        raise ValueError(f"Unknown router interface: {port_id}")

    @property
    def subinterfaces(self) -> Mapping[str, Subinterface]:
        return MappingProxyType(self._subinterfaces)

    def add_subinterface(self, parent_id: str, number: int, vlan_id: int | None = None) -> str:
        self._physical_port(parent_id)
        if type(number) is not int or number < 0:
            raise ValueError("Subinterface number must be a nonnegative integer")
        tag = number if vlan_id is None else vlan_id
        if type(tag) is not int or not 1 <= tag <= 4094:
            raise ValueError("VLAN ID must be between 1 and 4094")
        name = f"{parent_id}.{number}"
        config = Subinterface(parent_id, tag)
        if name in self._subinterfaces or any(port.id == name for port in self.device.interfaces):
            raise ValueError(f"Interface already exists: {name}")
        if config in self._subinterfaces.values():
            raise ValueError(f"VLAN {tag} already assigned on {parent_id}")
        self._subinterfaces[name] = config
        return name

    def set_encapsulation(self, name: str, vlan_id: int) -> None:
        parent, number = name.rsplit(".", 1)
        if name not in self._subinterfaces:
            self.add_subinterface(parent, int(number), vlan_id)
            return
        if not 1 <= vlan_id <= 4094:
            raise ValueError("Invalid subinterface VLAN")
        config = Subinterface(parent, vlan_id)
        if any(other != name and existing == config for other, existing in self._subinterfaces.items()):
            raise ValueError(f"VLAN {vlan_id} already assigned on {parent}")
        self._subinterfaces[name] = config

    def decapsulate(self, parent_id: str, frame: EthernetFrame) -> tuple[str, EthernetFrame] | None:
        port = self._physical_port(parent_id)
        if not port.admin_up or not port.link_up:
            return None
        if not frame.vlan_id:
            return parent_id, frame if frame.vlan_id is None else replace(frame, vlan_id=None)
        for name, config in self._subinterfaces.items():
            if config.parent_id == parent_id and config.vlan_id == frame.vlan_id:
                return name, replace(frame, vlan_id=None)
        return None

    def encapsulate(self, port_id: str, frame: EthernetFrame) -> tuple[str, EthernetFrame] | None:
        config = self._subinterfaces.get(port_id)
        port = self._physical_port(config.parent_id if config else port_id)
        if not port.admin_up or not port.link_up:
            return None
        if frame.vlan_id is not None:
            raise ValueError("Expected an untagged outgoing frame")
        return port.id, replace(frame, vlan_id=config.vlan_id) if config else frame

    @property
    def addresses(self) -> Mapping[str, IPv4Interface]:
        return MappingProxyType(self._addresses)

    @property
    def connected_routes(self) -> dict[IPv4Network, str]:
        return self.connected_routes_in(None)

    def connected_routes_in(self, vrf: str | None) -> dict[IPv4Network, str]:
        active = {port.id for port in self.device.interfaces if port.admin_up and port.link_up}
        active.update(name for name, config in self._subinterfaces.items() if config.parent_id in active)
        return {
            address.network: name for name, address in self._addresses.items() if name in active and self._port_vrfs.get(name) == vrf
        }

    def interface_vrf(self, port_id: str) -> str | None:
        if port_id not in self._subinterfaces:
            self._physical_port(port_id)
        return self._port_vrfs.get(port_id)

    def set_interface_vrf(self, port_id: str, vrf: str | None) -> None:
        self.interface_vrf(port_id)
        if vrf is not None and not vrf.strip():
            raise ValueError("VRF name must not be empty")
        if port_id in self._addresses:
            self._check_overlap(port_id, self._addresses[port_id].network, vrf)
        if vrf is None:
            self._port_vrfs.pop(port_id, None)
        else:
            self._port_vrfs[port_id] = vrf

    def set_address(self, port_id: str, address: IPv4Interface | str | None) -> None:
        if port_id not in self._subinterfaces:
            self._physical_port(port_id)
        if address is None:
            self._addresses.pop(port_id, None)
            return

        interface = IPv4Interface(address)
        network = interface.network
        if network.prefixlen < 31 and interface.ip in (network.network_address, network.broadcast_address):
            raise ValueError(f"Unusable host address: {interface}")
        self._check_overlap(port_id, network, self._port_vrfs.get(port_id))
        self._addresses[port_id] = interface

    def _check_overlap(self, port_id: str, network: IPv4Network, vrf: str | None) -> None:
        for other_port, other in self._addresses.items():
            if other_port != port_id and self._port_vrfs.get(other_port) == vrf and network.overlaps(other.network):
                raise ValueError(f"{network} overlaps {other.network} on {other_port}")
