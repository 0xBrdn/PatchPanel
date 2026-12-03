from ipaddress import IPv4Address

import pytest

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.session import IosSession
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.switch import Switch
from patchpanel.packets.frame import L3Payload, TcpSegment

pytestmark = pytest.mark.v1


@pytest.fixture
def session() -> IosSession:
    ports = [NetworkInterface(name, 1000, link_up=True) for name in ("Gi1", "Gi2")]
    return IosSession("Edge", IosMode.CONFIG, Switch(PhysicalDevice("edge", "switch", "lab", interfaces=ports)))


def test_configure_vrf_routes_and_numbered_acls(session: IosSession) -> None:
    for command in (
        "ip vrf blue", "exit", "int Gi1", "ip vrf forwarding blue",
        "ip address 10.1.0.1 255.255.255.0", "ip access-group 101 in", "int Gi2",
        "ip vrf forwarding blue", "ip add 10.2.0.1 255.255.255.0", "exit",
        "ip route vrf blue 0.0.0.0 0.0.0.0 10.2.0.2",
        "access-list 101 permit tcp 10.1.0.0 0.0.0.255 host 192.0.2.8 eq 443",
        "access-list 101 deny ip any any", "access-list 1 deny host 10.1.0.9", "end",
    ):
        session.execute(command)
    packet = L3Payload(IPv4Address("10.1.0.8"), IPv4Address("192.0.2.8"), 6, TcpSegment(1234, 443))
    router = session.switch.routing
    assert router.forward(packet, "Gi1")[0].port_id == "Gi2"
    assert router.lookup(packet.destination_ip) is None
    assert "0.0.0.0/0 via 10.2.0.2" in session.execute("sh ip route vrf blue")
    assert "10.1.0.1" in session.execute("sh ip int br")
    assert "20 deny ip any any" in session.execute("sh access-lists")
    fresh = IosSession("Edge", IosMode.PRIV, session.switch)
    assert "Standard IP access list 1" in fresh.execute("show access-lists")
    fresh.execute("copy running-config startup-config")
    assert " ip access-group 101 in" in session.switch.startup_config
    fresh.execute("conf t")
    fresh.execute("no access-list 101")
    fresh.execute("access-list 101 deny ip any any")
    assert router.forward(packet, "Gi1") is None
    fresh.execute("int Gi1")
    fresh.execute("no ip access-group 101 in")
    assert router.forward(packet, "Gi1") is not None


def test_ospf_network_and_static_route(session: IosSession) -> None:
    session.execute("int Gi1")
    session.execute("ip address 192.0.2.1 255.255.255.0")
    session.execute("exit")
    session.execute("ip route 198.51.100.0 255.255.255.0 192.0.2.2")
    session.execute("router ospf 10")
    assert session.prompt == "Edge(config-router)#"
    session.execute("network 192.0.2.0 0.0.0.255 area 0")
    with pytest.raises(ValueError):
        session.execute("network 198.51.100.0 0.0.0.255 area 1")
    session.execute("end")
    assert "S    198.51.100.0/24 via 192.0.2.2" in session.execute("sh ip route")
    assert "router ospf 10\n network 192.0.2.0 0.0.0.255 area 0" in session.execute("sh run")


def test_invalid_rule_does_not_change_bound_acl(session: IosSession) -> None:
    session.execute("access-list 100 permit udp any any eq 53")
    with pytest.raises(ValueError):
        session.execute("access-list 100 permit icmp any any eq 53")
    session.execute("end")
    assert session.execute("show access-lists").splitlines() == [
        "Extended IP access list 100", " 10 permit udp any any eq 53",
    ]


def test_address_and_acl_on_existing_subinterface(session: IosSession) -> None:
    session.switch.routing.add_subinterface("Gi1", 10)
    session.execute("int Gi1.10")
    session.execute("ip address 10.1.0.1 255.255.255.0")
    session.execute("ip access-group 10 out")
    session.execute("end")
    rows = [line.split() for line in session.execute("sh ip int br").splitlines()]
    assert ["Gi1.10", "10.1.0.1", "YES", "manual", "up", "up"] in rows
    assert "interface Gi1.10\n encapsulation dot1Q 10\n ip address 10.1.0.1" in session.execute("sh run")
