from ipaddress import IPv4Address, IPv4Network

import pytest

from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.router import Route, Router
from patchpanel.packets.frame import L3Payload

pytestmark = pytest.mark.v1


def router(name: str, **addresses: str) -> Router:
    ports = [NetworkInterface(port, 1000, link_up=True) for port in addresses]
    device = Router(PhysicalDevice(name, "router", "lab", interfaces=ports))
    for port, address in addresses.items():
        device.set_address(port, address)
    device.set_ospf_area(0)
    return device


def test_adjacency_requires_matching_area_subnet_and_active_link() -> None:
    a = router("A", lan="192.0.2.1/24")
    b = router("B", lan="192.0.2.2/24")
    assert not a.ospf_neighbors
    a.connect_ospf("lan", b, "lan")
    assert a.ospf_neighbors == (("lan", b, IPv4Address("192.0.2.2")),)
    assert b.ospf_neighbors == (("lan", a, IPv4Address("192.0.2.1")),)
    for area in (1, None):
        b.set_ospf_area(area)
        assert not a.ospf_neighbors and not b.ospf_neighbors
    b.set_ospf_area(0)
    b.set_address("lan", "192.0.2.2/25")
    assert not a.ospf_neighbors
    b.set_address("lan", "192.0.2.2/24")
    b.device.interfaces[0].link_up = False
    assert not a.ospf_neighbors and not b.ospf_neighbors


def test_routes_converge_and_withdraw_across_a_cycle() -> None:
    a = router("A", ab="10.0.0.0/31", ac="10.0.0.2/31")
    b = router("B", ba="10.0.0.1/31", bc="10.0.0.4/31")
    c = router("C", ca="10.0.0.3/31", cb="10.0.0.5/31", lan="192.0.2.1/24")
    a.connect_ospf("ab", b, "ba")
    b.connect_ospf("bc", c, "cb")
    c.connect_ospf("ca", a, "ac")
    network = IPv4Network("192.0.2.0/24")
    packet = L3Payload(IPv4Address("10.0.0.1"), IPv4Address("192.0.2.2"), 17, b"")
    direct = Route(network, "ac", IPv4Address("10.0.0.3"))
    indirect = Route(network, "ab", IPv4Address("10.0.0.1"))
    assert a.ospf_routes[network] == direct
    assert a.forward(packet)[0] == direct
    a.set_static_route(network, "10.0.0.1")
    assert a.lookup(packet.destination_ip) == indirect
    a.set_static_route(network, None)
    a.disconnect_ospf("ac", c, "ca")
    assert a.lookup(packet.destination_ip) == indirect
    c.device.interfaces[2].admin_up = False
    assert a.forward(packet) is None
    c.device.interfaces[2].admin_up = True
    assert a.lookup(packet.destination_ip) == indirect
