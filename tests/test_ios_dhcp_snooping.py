from ipaddress import IPv4Address

import pytest

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.session import IosSession
from patchpanel.core.clock import SimClock
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.switch import Switch
from patchpanel.packets.dhcp import DhcpAck, DhcpRequest


def test_snooping_configuration_and_binding_display() -> None:
    ports = [NetworkInterface(name, 1000) for name in ("Gi1", "Gi2")]
    switch = Switch(PhysicalDevice("sw", "switch", "closet", interfaces=ports))
    clock = SimClock(1)
    session = IosSession("sw", IosMode.CONFIG, switch, clock=clock)
    for command in ("ip dhcp snooping", "ip dhcp snooping vlan 1,4-6", "no ip dhcp snooping vlan 5",
                    "interface Gi2", "ip dhcp snooping trust", "ip dhcp snooping limit rate 20", "end"):
        session.execute(command)
    status = session.execute("sh ip dh sn")
    assert "DHCP snooping is enabled" in status
    assert "Configured VLANs: 1,4,6" in status
    assert ["Gi2", "yes", "20"] in [line.split() for line in status.splitlines()]
    config = session.execute("show running-config")
    assert "ip dhcp snooping vlan 1,4,6" in config
    assert "interface Gi2\n ip dhcp snooping trust\n ip dhcp snooping limit rate 20" in config

    mac = "02:00:00:00:00:01"
    server, client = IPv4Address("192.0.2.1"), IPv4Address("192.0.2.2")
    switch.dhcp_snooping.forwarded(DhcpRequest(1, mac, server, client), 1, "Gi1", ["Gi2"], 0)
    switch.dhcp_snooping.forwarded(DhcpAck(1, mac, server, client, 1), 1, "Gi2", ["Gi1"], 0)
    assert [mac, str(client), "1", "1", "Gi1"] in [
        line.split() for line in session.execute("show ip dhcp snooping binding").splitlines()
    ]
    clock.advance()
    assert "Total bindings: 0" in session.execute("show ip dhcp snooping binding")
    session.execute("conf t")
    with pytest.raises(ValueError):
        session.execute("ip dhcp snooping vlan 2,4095")
    assert switch.dhcp_snooping.vlans == {1, 4, 6}
    for command in ("no ip dhcp snooping", "interface Gi2", "no ip dhcp snooping trust",
                    "no ip dhcp snooping limit rate", "end"):
        session.execute(command)
    assert "DHCP snooping is disabled" in session.execute("show ip dhcp snooping")
    assert switch.dhcp_snooping.rate_limit("Gi2") is None
    assert not switch.dhcp_snooping.trusted_ports
