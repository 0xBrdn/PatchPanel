from ipaddress import IPv4Address, IPv4Network

import pytest

from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.router import Router
from patchpanel.packets.frame import L3Payload

pytestmark = pytest.mark.v1


def make_router(name: str, *ports: str) -> Router:
    interfaces = [NetworkInterface(port, 1000, link_up=True) for port in ports]
    return Router(PhysicalDevice(name, "router", "lab", interfaces=interfaces))


def test_ingress_selects_connected_static_and_local_addresses() -> None:
    router = make_router("r1", "trunk", "global")
    packet = L3Payload(IPv4Address("192.0.2.9"), IPv4Address("203.0.113.1"), 17, b"")
    router.set_address("global", "203.0.113.1/24")
    for tag, vrf, gateway in [(10, "red", "192.0.2.2"), (20, "blue", "192.0.2.3")]:
        port = router.add_subinterface("trunk", tag)
        router.set_interface_vrf(port, vrf)
        router.set_address(port, "192.0.2.1/24")
        router.set_static_route("0.0.0.0/0", gateway, vrf=vrf)
    for port, gateway in [("trunk.10", "192.0.2.2"), ("trunk.20", "192.0.2.3")]:
        route, forwarded = router.forward(packet, port)
        assert (route.port_id, str(route.next_hop), forwarded.ttl) == (port, gateway, 63)
    assert router.forward(packet, "global") is None
    assert router.lookup("192.0.2.9") is None
    router.set_static_route("0.0.0.0/0", None, vrf="red")
    assert router.forward(packet, "trunk.10") is None
    assert router.forward(packet, "trunk.20") is not None
    with pytest.raises(ValueError, match="overlaps"):
        router.set_interface_vrf("trunk.20", "red")
    assert router.interface_vrf("trunk.20") == "blue"


def test_ospf_exchanges_only_the_link_routing_table() -> None:
    a = make_router("a", "uplink")
    b = make_router("b", "downlink", "tenant", "private")
    a.set_interface_vrf("uplink", "local-name")
    b.set_interface_vrf("downlink", "tenant-a")
    b.set_interface_vrf("tenant", "tenant-a")
    a.set_address("uplink", "10.0.0.0/31")
    b.set_address("downlink", "10.0.0.1/31")
    b.set_address("tenant", "192.0.2.1/24")
    b.set_address("private", "198.51.100.1/24")
    a.set_ospf_area(0)
    b.set_ospf_area(0)
    a.connect_ospf("uplink", b, "downlink")
    assert set(a.ospf_routes_in("local-name")) == {IPv4Network("192.0.2.0/24")}
    assert not a.ospf_routes
    b.set_interface_vrf("tenant", None)
    assert not a.ospf_routes_in("local-name")
