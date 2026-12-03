from ipaddress import IPv4Interface, IPv4Network

import pytest

from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.router import Router

pytestmark = pytest.mark.v1


@pytest.fixture
def router() -> Router:
    ports = [NetworkInterface(name, 1000, link_up=True) for name in ("Gi0", "Gi1")]
    return Router(PhysicalDevice("r1", "router", "office", interfaces=ports))


def test_connected_routes_follow_address_and_link_state(router: Router) -> None:
    port = router.device.interfaces[0]
    port.link_up = False
    router.set_address("Gi0", "192.0.2.1/255.255.255.0")
    router.set_address("Gi1", IPv4Interface("198.51.100.0/31"))
    peer_route = {IPv4Network("198.51.100.0/31"): "Gi1"}
    assert router.addresses["Gi0"] == IPv4Interface("192.0.2.1/24")
    assert router.connected_routes == peer_route
    port.link_up = True
    assert router.connected_routes == peer_route | {IPv4Network("192.0.2.0/24"): "Gi0"}
    port.admin_up = False
    assert router.connected_routes == peer_route
    router.set_address("Gi0", "203.0.113.1/32")
    port.admin_up = True
    assert router.connected_routes == peer_route | {IPv4Network("203.0.113.1/32"): "Gi0"}
    router.set_address("Gi0", None)
    assert "Gi0" not in router.addresses
    assert router.connected_routes == peer_route


@pytest.mark.parametrize("address", ["2001:db8::1/64", "192.0.2.1/33", "192.0.2.255/24", "198.51.100.9/28"])
def test_invalid_reassignment_preserves_routes(router: Router, address: str) -> None:
    router.set_address("Gi0", "192.0.2.1/24")
    router.set_address("Gi1", "198.51.100.1/24")
    before = router.connected_routes
    with pytest.raises(ValueError):
        router.set_address("Gi0", address)
    assert router.connected_routes == before
    with pytest.raises(ValueError, match="Unknown router interface"):
        router.set_address("Gi2", None)
