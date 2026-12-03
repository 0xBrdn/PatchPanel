from ipaddress import IPv4Address

import pytest

pygame = pytest.importorskip("pygame")

from patchpanel.ad.auth import AuthenticationService
from patchpanel.cli.linux.state import ShellState
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.firewall import Firewall
from patchpanel.packets.frame import L3Payload, UdpDatagram
from patchpanel.ui.room_map import example_map
from patchpanel.ui.security_panel import SecurityPanel

pytestmark = pytest.mark.v1


def test_directory_and_live_events_share_domain():
    layout = example_map()
    domain = layout.domains[0]
    state = ShellState("operator", "desk-pc")
    state.directory = AuthenticationService(domain)
    layout.linux_hosts["desk-pc"] = state
    panel = SecurityPanel(layout)
    assert panel.rows().count(domain.name) == 1
    assert any("Operators" in row for row in panel.rows())
    panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB))
    assert not panel.rows()
    domain.record_logon("operator", "Kerberos", failure="Account locked")
    assert "4625" in panel.rows()[0]
    assert "Account locked" in panel.rows()[1]


def test_live_firewall_denial_shows_endpoints_and_reason():
    layout = example_map()
    ports = [NetworkInterface(name, 1000, link_up=True) for name in ("in", "out")]
    firewall = Firewall(PhysicalDevice("edge", "firewall", "office", interfaces=ports))
    layout.firewalls["edge"] = firewall
    panel = SecurityPanel(layout)
    panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT))
    assert not panel.rows()
    firewall.set_address("out", "192.0.2.1/24")
    packet = L3Payload(IPv4Address("198.51.100.1"), IPv4Address("192.0.2.2"), 17, UdpDatagram(1000, 53))
    firewall.forward(packet, "in", now=10)
    assert "No zone policy" in panel.rows()[0]
    assert "192.0.2.2:53" in panel.rows()[1]
