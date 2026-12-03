from ipaddress import IPv4Address

import pytest

from patchpanel.cli.ios.diagnostics import Ipv4Diagnostics
from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.parser import InvalidInput
from patchpanel.cli.ios.session import IosSession
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.host import HostNic
from patchpanel.network.switch import Switch
from patchpanel.packets.dhcp import DhcpAck

pytestmark = pytest.mark.v1


def test_ping_resolves_peer_and_reports_live_arp_and_routes() -> None:
    port = NetworkInterface("Gi1", 1000, "02:00:00:00:00:01", link_up=True)
    source = HostNic(port, IPv4Address("192.0.2.1"))
    peer = HostNic(NetworkInterface("eth0", 1000, "02:00:00:00:00:02", link_up=True), IPv4Address("192.0.2.2"))
    switch = Switch(PhysicalDevice("sw", "switch", "office", interfaces=[port]))
    session = IosSession("Switch", IosMode.PRIV, switch, diagnostics=Ipv4Diagnostics(source, 24, peer.receive))
    assert session.execute("pi 192.0.2.2") == "!!!!!\nSuccess rate is 100 percent (5/5)"
    arp = session.execute("sh ar")
    assert arp and arp.splitlines()[-1].split() == ["Internet", "192.0.2.2", peer.mac, "ARPA", "Gi1"]
    gateway = IPv4Address("192.0.2.254")
    source.lease = DhcpAck(1, source.mac, gateway, IPv4Address("192.0.2.1"), 600, gateway)
    routes = session.execute("sh ip ro")
    assert routes and "192.0.2.0/24 is directly connected, Gi1" in routes
    assert "0.0.0.0/0 via 192.0.2.254" in routes
    peer.interface.link_up = False
    assert session.execute("ping 192.0.2.2") == ".....\nSuccess rate is 0 percent (0/5)"
    port.admin_up = False
    assert session.execute("show ip route") == "Gateway of last resort is not set"


@pytest.mark.parametrize("line", ["ping 192.0.2.2", "show arp", "show ip route"])
def test_diagnostics_require_privileged_mode(line: str) -> None:
    switch = Switch(PhysicalDevice("sw", "switch", "office"))
    session = IosSession("Switch", switch=switch)
    with pytest.raises(InvalidInput):
        session.execute(line)
