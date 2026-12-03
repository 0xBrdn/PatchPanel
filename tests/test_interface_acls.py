from dataclasses import replace
from ipaddress import IPv4Address

import pytest

from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.acl import AclAction, ExtendedRule, IPv4Acl, StandardRule
from patchpanel.network.router import Router
from patchpanel.network.switch import Switch
from patchpanel.packets.frame import L3Payload, TcpSegment

pytestmark = pytest.mark.v1


@pytest.mark.parametrize("kind", ["router", "switch"])
def test_routed_interface_acls(kind: str) -> None:
    ports = [NetworkInterface(name, 1000, link_up=True) for name in ("lan", "trunk")]
    device = PhysicalDevice("edge", kind, "rack", interfaces=ports)
    router = Router(device) if kind == "router" else Switch(device).routing
    wan = router.add_subinterface("trunk", 12)
    router.set_address("lan", "192.0.2.1/24")
    router.set_address(wan, "198.51.100.1/24")
    packet = L3Payload(IPv4Address("192.0.2.2"), IPv4Address("198.51.100.2"), 6, TcpSegment(49152, 443))
    expected = router.forward(packet, "lan")
    assert expected is not None and expected[0].port_id == wan

    router.bind_acl("lan", "out", IPv4Acl())
    router.bind_acl(wan, "in", IPv4Acl())
    assert router.forward(packet, "lan") == expected

    router.bind_acl("lan", "in", IPv4Acl())
    assert router.forward(packet, "lan") is None
    router.bind_acl("lan", "in", IPv4Acl((StandardRule(AclAction.PERMIT),)))
    https = ExtendedRule(AclAction.PERMIT, protocol=6, destination_port=443)
    router.bind_acl(wan, "out", IPv4Acl((https,)))
    assert router.forward(packet, "lan") == expected
    http = replace(packet, payload=TcpSegment(49152, 80))
    assert router.forward(http, "lan") is None
    assert router.forward(http) is None
    router.bind_acl(wan, "out", None)
    assert router.forward(http, "lan") is not None
    assert router.forward(replace(packet, destination_ip=packet.source_ip), wan) is None


def test_invalid_binding_is_rejected() -> None:
    router = Router(PhysicalDevice("edge", "router", "rack", interfaces=[NetworkInterface("lan", 1000)]))
    with pytest.raises(ValueError, match="Unknown router interface"):
        router.bind_acl("missing", "in", IPv4Acl())
    with pytest.raises(ValueError, match="direction"):
        router.bind_acl("lan", "both", IPv4Acl())
