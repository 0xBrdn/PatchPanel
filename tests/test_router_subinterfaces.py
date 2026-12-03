from dataclasses import replace
from ipaddress import IPv4Network

import pytest

from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.router import Router
from patchpanel.packets.frame import EthernetFrame, L2Payload

pytestmark = pytest.mark.v1


FRAME = EthernetFrame("02:00:00:00:00:01", "02:00:00:00:00:02", 0x0800, L2Payload())


@pytest.fixture
def router() -> Router:
    ports = [NetworkInterface(name, 1000, link_up=True) for name in ("Gi0/0", "Gi0/1")]
    return Router(PhysicalDevice("r1", "router", "office", interfaces=ports))


def test_vlan_tags_select_subinterfaces_per_parent(router: Router) -> None:
    first = router.add_subinterface("Gi0/0", 10)
    second = router.add_subinterface("Gi0/0", 11, vlan_id=20)
    other = router.add_subinterface("Gi0/1", 10)
    for name, parent, tag in [(first, "Gi0/0", 10), (second, "Gi0/0", 20), (other, "Gi0/1", 10)]:
        tagged = replace(FRAME, vlan_id=tag)
        assert router.encapsulate(name, FRAME) == (parent, tagged)
        assert router.decapsulate(parent, tagged) == (name, FRAME)
    assert router.decapsulate("Gi0/1", replace(FRAME, vlan_id=20)) is None
    assert router.decapsulate("Gi0/0", FRAME) == ("Gi0/0", FRAME)
    assert router.encapsulate("Gi0/0", FRAME) == ("Gi0/0", FRAME)


@pytest.mark.parametrize("state", ["link_up", "admin_up"])
def test_subinterface_routes_and_frames_follow_parent(router: Router, state: str) -> None:
    name = router.add_subinterface("Gi0/0", 10)
    router.set_address(name, "192.0.2.1/24")
    expected = {IPv4Network("192.0.2.0/24"): "Gi0/0.10"}
    assert router.connected_routes == expected
    setattr(router.device.interfaces[0], state, False)
    assert router.connected_routes == {}
    assert router.encapsulate(name, FRAME) is None
    assert router.decapsulate("Gi0/0", replace(FRAME, vlan_id=10)) is None
    setattr(router.device.interfaces[0], state, True)
    assert router.connected_routes == expected


def test_invalid_bindings_preserve_existing_subinterface(router: Router) -> None:
    name = router.add_subinterface("Gi0/0", 10)
    for parent, number, tag in [("missing", 10, 10), ("Gi0/0", 10, 20), ("Gi0/0", 20, 10),
                                ("Gi0/0", 20, 0), ("Gi0/0", 20, 4095)]:
        with pytest.raises(ValueError):
            router.add_subinterface(parent, number, tag)
    assert router.encapsulate(name, FRAME) == ("Gi0/0", replace(FRAME, vlan_id=10))
