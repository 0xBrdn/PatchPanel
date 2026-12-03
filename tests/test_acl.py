from dataclasses import replace
from ipaddress import IPv4Address, IPv4Network

import pytest

from patchpanel.network.acl import AclAction, ExtendedRule, IPv4Acl, StandardRule
from patchpanel.packets.frame import L3Payload, TcpSegment, UdpDatagram

pytestmark = pytest.mark.v1


PACKET = L3Payload(IPv4Address("192.0.2.7"), IPv4Address("198.51.100.8"), 6, TcpSegment(49152, 443))


def test_standard_rules_use_first_match_and_implicit_deny() -> None:
    block_host = StandardRule(AclAction.DENY, IPv4Network("192.0.2.7/32"))
    allow_subnet = StandardRule(AclAction.PERMIT, IPv4Network("192.0.2.0/24"))
    acl = IPv4Acl((block_host, allow_subnet))
    assert acl.evaluate(PACKET) is AclAction.DENY
    assert acl.evaluate(replace(PACKET, source_ip=IPv4Address("192.0.2.9"))) is AclAction.PERMIT
    assert acl.evaluate(replace(PACKET, source_ip=IPv4Address("203.0.113.1"))) is AclAction.DENY
    assert IPv4Acl((allow_subnet, block_host)).evaluate(PACKET) is AclAction.PERMIT
    assert IPv4Acl().evaluate(PACKET) is AclAction.DENY


def test_extended_rule_requires_every_configured_field() -> None:
    rule = ExtendedRule(
        AclAction.PERMIT, IPv4Network("192.0.2.0/24"), destination=IPv4Network("198.51.100.0/24"),
        protocol=6, source_port=49152, destination_port=443,
    )
    assert rule.matches(PACKET)
    assert not rule.matches(replace(PACKET, source_ip=IPv4Address("203.0.113.1")))
    assert not rule.matches(replace(PACKET, destination_ip=IPv4Address("203.0.113.1")))
    assert not rule.matches(replace(PACKET, protocol=17, payload=UdpDatagram(49152, 443)))
    assert not rule.matches(replace(PACKET, payload=TcpSegment(49151, 443)))
    assert not rule.matches(replace(PACKET, payload=TcpSegment(49152, 80)))
    assert not rule.matches(replace(PACKET, payload=b""))


def test_protocol_only_and_udp_port_zero() -> None:
    packet = replace(PACKET, protocol=17, payload=UdpDatagram(0, 65535))
    assert ExtendedRule(AclAction.PERMIT, protocol=17, source_port=0).matches(packet)
    assert ExtendedRule(AclAction.PERMIT, protocol=17).matches(replace(packet, payload=b""))
    assert ExtendedRule(AclAction.PERMIT).matches(packet)


@pytest.mark.parametrize(("protocol", "port"), [(256, None), (1, 80), (None, 80), (6, -1), (17, 65536)])
def test_invalid_extended_rules(protocol: int | None, port: int | None) -> None:
    with pytest.raises(ValueError):
        ExtendedRule(AclAction.DENY, protocol=protocol, destination_port=port)
