from dataclasses import replace
from ipaddress import IPv4Address

import pytest

from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.dai import DaiDrop
from patchpanel.network.switch import Switch
from patchpanel.packets.arp import ArpReply, ArpRequest
from patchpanel.packets.dhcp import DhcpAck, DhcpRequest
from patchpanel.packets.frame import EthernetFrame

MAC = "02:00:00:00:00:01"
HOST = IPv4Address("192.0.2.10")
SERVER = IPv4Address("192.0.2.1")
REQUEST = EthernetFrame(MAC, "ff:ff:ff:ff:ff:ff", 0x0806, ArpRequest(HOST, MAC, SERVER))


@pytest.fixture
def switch() -> Switch:
    ports = [NetworkInterface(name, 1000, link_up=True) for name in ("client", "uplink", "guest")]
    switch = Switch(PhysicalDevice("sw", "switch", "closet", interfaces=ports))
    switch.dai.vlans.add(1)
    return switch


def test_binding_scope_and_expiry(switch: Switch) -> None:
    snooping = switch.dhcp_snooping
    snooping.trusted_ports.add("uplink")
    snooping.forwarded(DhcpRequest(1, MAC, SERVER, HOST), 1, "client", ["uplink"], 0)
    snooping.forwarded(DhcpAck(1, MAC, SERVER, HOST, 5), 1, "uplink", ["client"], 0)
    assert switch.forward(REQUEST, "client", 1)
    assert not switch.forward(REQUEST, "guest", 2)
    assert switch.lookup(MAC, 2) == "client"
    assert not switch.forward(REQUEST, "client", 5)
    assert switch.dai.violations[-1].reason is DaiDrop.BINDING


def test_acl_and_trust(switch: Switch) -> None:
    reply = replace(REQUEST, payload=ArpReply(HOST, MAC, SERVER, "02:00:00:00:00:02"))
    switch.dai.set_acl_rule(1, HOST, MAC, permit=True)
    assert switch.forward(reply, "client", 0)
    assert not switch.forward(replace(reply, source_mac="02:00:00:00:00:03"), "client", 0)
    assert switch.dai.violations[-1].reason is DaiDrop.SOURCE
    switch.dai.set_acl_rule(1, HOST, MAC, permit=False)
    assert not switch.forward(reply, "client", 0)
    assert switch.dai.violations[-1].reason is DaiDrop.ACL
    switch.dai.trusted_ports.add("uplink")
    assert switch.forward(reply, "uplink", 0)
    switch.dai.vlans.clear()
    assert switch.forward(reply, "client", 0)


def test_rate_window_and_port_recovery(switch: Switch) -> None:
    switch.dai.set_acl_rule(1, HOST, MAC, permit=True)
    switch.dai.set_rate_limit("client", 1)
    assert switch.forward(REQUEST, "client", 0)
    assert switch.forward(REQUEST, "client", 1)
    assert not switch.forward(REQUEST, "client", 1.5)
    assert switch.is_err_disabled("client")
    assert switch.dai.violations[-1].reason is DaiDrop.RATE
    assert "client" not in switch.forward(REQUEST, "guest", 2)
    switch.clear_err_disabled("client")
    assert switch.forward(REQUEST, "client", 2)
