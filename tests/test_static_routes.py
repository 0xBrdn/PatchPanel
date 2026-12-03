from dataclasses import replace
from ipaddress import IPv4Address, IPv4Network

import pytest

from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.router import Route, Router
from patchpanel.packets.frame import L3Payload

pytestmark = pytest.mark.v1


@pytest.fixture
def router() -> Router:
    ports = [NetworkInterface(name, 1000, link_up=True) for name in ("Gi0", "Gi1")]
    router = Router(PhysicalDevice("r1", "router", "office", interfaces=ports))
    router.set_address("Gi0", "192.0.2.1/24")
    router.set_address(router.add_subinterface("Gi1", 10), "198.51.100.1/24")
    return router


def test_longest_active_prefix_and_default_route(router: Router) -> None:
    router.set_static_route("203.0.113.0/25", "198.51.100.2")
    router.set_static_route("203.0.113.0/24", "192.0.2.2")
    router.set_static_route("0.0.0.0/0", "192.0.2.254")
    assert router.lookup("203.0.113.3") == Route(IPv4Network("203.0.113.0/25"), "Gi1.10", IPv4Address("198.51.100.2"))
    router.device.interfaces[1].link_up = False
    assert router.lookup("203.0.113.3") == Route(IPv4Network("203.0.113.0/24"), "Gi0", IPv4Address("192.0.2.2"))
    router.set_static_route("203.0.113.0/24", None)
    assert router.lookup("203.0.113.3") == Route(IPv4Network("0.0.0.0/0"), "Gi0", IPv4Address("192.0.2.254"))


def test_connected_route_wins_tie_and_forward_decrements_ttl_once(router: Router) -> None:
    router.set_static_route("192.0.2.0/24", "198.51.100.2")
    packet = L3Payload(IPv4Address("198.51.100.2"), IPv4Address("192.0.2.2"), 17, b"data", ttl=2)
    forwarded = router.forward(packet)
    assert forwarded == (
        Route(IPv4Network("192.0.2.0/24"), "Gi0", packet.destination_ip),
        replace(packet, ttl=1),
    )
    assert packet.ttl == 2
    for ttl in (0, 1):
        assert router.forward(replace(packet, ttl=ttl)) is None
    assert router.forward(replace(packet, destination_ip=IPv4Address("192.0.2.1"))) is None
    assert router.forward(replace(packet, destination_ip=IPv4Address("203.0.113.2"))) is None


@pytest.mark.parametrize("ttl", [-1, 256, 1.5])
def test_ttl_requires_an_unsigned_byte(ttl: int) -> None:
    with pytest.raises(ValueError, match="TTL"):
        L3Payload(IPv4Address("192.0.2.1"), IPv4Address("192.0.2.2"), 17, b"", ttl=ttl)
