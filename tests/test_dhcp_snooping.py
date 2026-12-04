from dataclasses import replace
from ipaddress import IPv4Address

import pytest

from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.dhcp_snooping import DhcpBinding
from patchpanel.network.switch import Switch
from patchpanel.packets.dhcp import DhcpAck, DhcpDiscover, DhcpMessage, DhcpOffer, DhcpRequest
from patchpanel.packets.frame import EthernetFrame, L3Payload, UdpDatagram

CLIENT = "02:00:00:00:00:01"
SERVER = "02:00:00:00:00:02"
SERVER_IP = IPv4Address("192.0.2.1")
ADDRESS = IPv4Address("192.0.2.20")


@pytest.fixture
def switch() -> Switch:
    ports = [NetworkInterface(name, 1000, link_up=True) for name in ("client", "uplink", "guest")]
    switch = Switch(PhysicalDevice("sw", "switch", "closet", interfaces=ports))
    switch.dhcp_snooping.enabled = True
    switch.dhcp_snooping.vlans.add(1)
    switch.dhcp_snooping.trusted_ports.add("uplink")
    return switch


def frame(message: DhcpMessage) -> EthernetFrame:
    server = isinstance(message, (DhcpOffer, DhcpAck))
    udp = UdpDatagram(67, 68, message) if server else UdpDatagram(68, 67, message)
    ip = L3Payload(SERVER_IP if server else IPv4Address(0), IPv4Address("255.255.255.255"), 17, udp)
    return EthernetFrame(SERVER if server else CLIENT, "ff:ff:ff:ff:ff:ff", 0x0800, ip)


def test_only_trusted_replies_pass_on_enabled_vlans(switch: Switch) -> None:
    offer = frame(DhcpOffer(1, CLIENT, SERVER_IP, ADDRESS, 10))
    assert not switch.forward(offer, "guest", 0)
    assert switch.lookup(SERVER, 0) is None
    assert "client" in switch.forward(offer, "uplink", 1)
    switch.dhcp_snooping.vlans.clear()
    assert "client" in switch.forward(offer, "guest", 2)


def test_binding_requires_matching_trusted_ack_and_expires(switch: Switch) -> None:
    request = DhcpRequest(1, CLIENT, SERVER_IP, ADDRESS)
    ack = DhcpAck(1, CLIENT, SERVER_IP, ADDRESS, 10)
    snooping = switch.dhcp_snooping
    switch.forward(frame(request), "client", 0)
    assert not switch.forward(frame(ack), "guest", 1)
    switch.forward(frame(replace(ack, transaction_id=2)), "uplink", 2)
    assert not snooping.bindings(2)
    switch.forward(frame(ack), "uplink", 3)
    assert snooping.bindings(12) == (DhcpBinding(1, "client", CLIENT, ADDRESS, 13),)
    assert not snooping.bindings(13)


def test_rate_limit_uses_per_port_simulation_time(switch: Switch) -> None:
    discover = frame(DhcpDiscover(1, CLIENT))
    switch.dhcp_snooping.set_rate_limit("client", 1)
    assert switch.forward(discover, "client", 0)
    assert not switch.forward(discover, "client", 0.9)
    assert switch.forward(discover, "guest", 0.9)
    assert switch.forward(discover, "client", 1)
