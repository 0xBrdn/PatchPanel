from dataclasses import replace

import pytest

from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.radius import RadiusServer, certificate_request, password_request
from patchpanel.network.switch import Dot1xState, Switch
from patchpanel.packets.frame import EthernetFrame, L2Payload
from patchpanel.packets.radius import AccessAccept

pytestmark = pytest.mark.v1


SECRET = b"switch secret"
MAC = "02:00:00:00:00:01"
DATA = EthernetFrame(MAC, "ff:ff:ff:ff:ff:ff", 0x0800, L2Payload())


@pytest.fixture
def switch() -> Switch:
    ports = [NetworkInterface(name, 1000, link_up=True) for name in ("client", "office", "guest")]
    switch = Switch(PhysicalDevice("switch", "switch", "rack", interfaces=ports))
    switch.add_vlan(20, "guest")
    switch.set_access_vlan("guest", 20)
    switch.set_dot1x_enabled("client", True)
    return switch


@pytest.mark.parametrize("use_timer", [True, False])
def test_mab_moves_only_the_session_to_guest_vlan(switch: Switch, use_timer: bool) -> None:
    server = RadiusServer(SECRET, mac_whitelist=[MAC], mac_vlans={MAC: 20})
    switch.configure_mab("client", server, SECRET, timeout=1)
    assert switch.forward(DATA, "client", 0) == ()
    if use_timer:
        switch.advance_mab(1)
    assert switch.forward(DATA, "client", 1) == ("guest",)
    assert switch.lookup(MAC, 1, 20) == "client"
    assert switch.lookup(MAC, 1, 1) is None
    reply = replace(DATA, source_mac="02:00:00:00:00:02", destination_mac=MAC)
    assert switch.forward(reply, "office", 2) == ()
    assert switch.forward(reply, "guest", 2) == ("client",)
    assert switch.port_vlans("client").access_vlan == 1
    switch.disable_mab("client")
    assert switch.access_vlan("client") == 1
    assert switch.lookup(MAC, 2, 20) is None


def test_authenticated_reply_binds_vlan_to_user_session(switch: Switch) -> None:
    server = RadiusServer(SECRET, users={"visitor": "pass"}, user_vlans={"visitor": 20})
    request = password_request(1, SECRET, "visitor", "pass")
    reply = server.authenticate(request)
    assert isinstance(reply, AccessAccept)
    assert reply.attributes.endswith(bytes((81, 5, 0)) + b"20")
    assert switch.apply_radius_reply("client", request, reply, SECRET)
    assert switch.access_vlan("client") == 20
    assert not switch.apply_radius_reply("client", request, replace(reply, vlan_id=1), SECRET)
    assert switch.dot1x_state("client") is Dot1xState.UNAUTHORIZED
    assert switch.forward(DATA, "client", 0) == ()


def test_unknown_remediation_vlan_keeps_port_closed(switch: Switch) -> None:
    server = RadiusServer(SECRET, client_certificates=[b"cert"], certificate_vlans={b"cert": 99})
    request = certificate_request(2, SECRET, b"cert")
    reply = server.authenticate(request)
    assert isinstance(reply, AccessAccept) and reply.vlan_id == 99
    assert not switch.apply_radius_reply("client", request, reply, SECRET)
    assert switch.forward(DATA, "client", 0) == ()
