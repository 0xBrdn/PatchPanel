from dataclasses import replace
from ipaddress import IPv4Address

import pytest

from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.acl import AclAction, ExtendedRule, IPv4Acl, StandardRule
from patchpanel.network.firewall import Firewall, Zone
from patchpanel.packets.frame import L3Payload, TcpFlag, TcpSegment, UdpDatagram
from patchpanel.packets.icmp import IcmpEchoReply, IcmpEchoRequest

pytestmark = pytest.mark.v1


QUERY = L3Payload(IPv4Address("192.0.2.1"), IPv4Address("198.51.100.2"), 17, UdpDatagram(49152, 53))
REPLY = L3Payload(QUERY.destination_ip, QUERY.source_ip, 17, UdpDatagram(53, 49152))


@pytest.fixture
def firewall() -> Firewall:
    ports = [NetworkInterface(name, 1000, link_up=True) for name in ("inside", "outside", "service")]
    firewall = Firewall(PhysicalDevice("fw1", "firewall", "rack", interfaces=ports), idle_timeout=10)
    firewall.set_zone("inside", Zone.LAN)
    firewall.set_zone("outside", Zone.WAN)
    firewall.set_zone("service", Zone.DMZ)
    return firewall


def test_reverse_lookup_preserves_direction_and_does_not_refresh_timeout(firewall: Firewall) -> None:
    first = firewall.track(QUERY, "inside", "outside", 0)
    assert first is not None and not first.seen_reply
    assert firewall.lookup_connection(REPLY, "outside", "inside", 2) == first
    assert firewall.lookup_connection(REPLY, "service", "inside", 2) is None
    assert firewall.lookup_connection(replace(REPLY, payload=UdpDatagram(53, 49153)), "outside", "inside", 2) is None
    reply = firewall.track(REPLY, "outside", "inside", 3)
    assert reply.flow == first.flow and reply.seen_reply
    assert len(firewall.connections) == 1
    assert firewall.lookup_connection(QUERY, "inside", "outside", 12) == reply
    assert firewall.lookup_connection(QUERY, "inside", "outside", 13) is None


def test_forward_tracks_only_routed_packets(firewall: Firewall) -> None:
    firewall.set_policy(Zone.LAN, Zone.WAN, IPv4Acl((StandardRule(AclAction.PERMIT),)))
    firewall.set_address("outside", "198.51.100.1/24")
    assert firewall.forward(replace(QUERY, ttl=1), "inside", now=0) is None
    assert not firewall.connections
    assert firewall.forward(QUERY, "inside", now=1) is not None
    assert firewall.lookup_connection(REPLY, "outside", "inside", 2) is not None


def test_zone_policy_logs_denials_and_allows_only_tracked_replies(firewall: Firewall) -> None:
    firewall.set_address("inside", "192.0.2.254/24")
    firewall.set_address("outside", "198.51.100.1/24")
    dns = ExtendedRule(AclAction.PERMIT, protocol=17, destination_port=53)
    firewall.set_policy(Zone.LAN, Zone.WAN, IPv4Acl((dns,)))
    assert firewall.forward(REPLY, "outside", now=0) is None
    assert firewall.alerts[-1].reason == "No zone policy"
    blocked = replace(QUERY, payload=UdpDatagram(49152, 123))
    assert firewall.forward(blocked, "inside", now=1) is None
    alert = firewall.alerts[-1]
    assert (alert.timestamp, alert.ingress, alert.egress) == (1, "inside", "outside")
    assert (alert.source_zone, alert.destination_zone) == (Zone.LAN, Zone.WAN)
    assert (alert.source_ip, alert.destination_ip) == (QUERY.source_ip, QUERY.destination_ip)
    assert (alert.protocol, alert.source_port, alert.destination_port) == (17, 49152, 123)
    assert alert.reason == "Denied by zone policy"
    assert not firewall.connections
    assert firewall.forward(QUERY, "inside", now=2) is not None
    assert firewall.forward(REPLY, "outside", now=3) is not None
    assert len(firewall.alerts) == 2
    assert firewall.forward(REPLY, "outside", now=13) is None
    assert firewall.forward(QUERY, "inside", now=14) is not None
    firewall.set_policy(Zone.LAN, Zone.WAN, None)
    assert firewall.forward(REPLY, "outside", now=15) is None


def test_zone_changes_invalidate_only_affected_connections(firewall: Firewall) -> None:
    interface = firewall.add_subinterface("inside", 20)
    assert firewall.track(QUERY, interface, "outside", 0) is None
    firewall.set_zone(interface, Zone.MGMT)
    management = firewall.track(QUERY, interface, "outside", 0)
    firewall.track(QUERY, "inside", "outside", 0)
    firewall.set_zone("inside", Zone.DMZ)
    assert list(firewall.connections.values()) == [management]
    firewall.set_zone(interface, None)
    assert not firewall.connections
    with pytest.raises(ValueError, match="Unknown router interface"):
        firewall.set_zone("missing", Zone.LAN)


def test_tcp_reset_and_icmp_echo_identifiers(firewall: Firewall) -> None:
    syn = replace(QUERY, protocol=6, payload=TcpSegment(49152, 53, flags=TcpFlag.SYN))
    reset = replace(REPLY, protocol=6, payload=TcpSegment(53, 49152, flags=TcpFlag.RST))
    firewall.track(QUERY, "inside", "outside", 0)
    firewall.track(syn, "inside", "outside", 0)
    firewall.track(reset, "outside", "inside", 1)
    assert firewall.lookup_connection(syn, "inside", "outside", 1) is None
    assert firewall.lookup_connection(QUERY, "inside", "outside", 1) is not None
    echo = replace(QUERY, protocol=1, payload=IcmpEchoRequest(7, 1))
    reply = replace(REPLY, protocol=1, payload=IcmpEchoReply(7, 1))
    assert firewall.track(reply, "outside", "inside", 2) is None
    entry = firewall.track(echo, "inside", "outside", 3)
    assert entry is not None and firewall.lookup_connection(reply, "outside", "inside", 4) == entry
    assert firewall.lookup_connection(replace(reply, payload=IcmpEchoReply(8, 1)), "outside", "inside", 4) is None
