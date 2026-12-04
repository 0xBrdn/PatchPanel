from ipaddress import IPv4Address, IPv4Network

import pytest

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.session import IosSession
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.switch import Switch
from patchpanel.packets.bgp import BgpKeepalive, BgpOpen, BgpUpdate


def test_ios_bgp_configuration_and_live_tables() -> None:
    switch = Switch(PhysicalDevice("r1", "router", "lab", interfaces=[NetworkInterface("wan", 1000, link_up=True)]))
    session = IosSession("r1", IosMode.CONFIG, switch)
    for command in ("interface wan", "ip address 192.0.2.1 255.255.255.0", "exit", "router bgp 64512",
                    "neighbor 192.0.2.2 remote-as 64513", "network 192.0.2.0 mask 255.255.255.0",
                    "network 10.0.0.0/8", "end"):
        session.execute(command)
    assert "64513  Idle  0" in session.execute("sh ip bgp sum")
    assert "192.0.2.0/24" in session.execute("sh ip bgp")
    assert "10.0.0.0/8" not in session.execute("sh ip bgp")
    peer = IPv4Address("192.0.2.2")
    process = switch.routing.bgp
    process.start(peer)
    process.transport_ready(peer, IPv4Address("192.0.2.1"))
    process.receive(peer, BgpOpen(64513, peer, 0))
    process.receive(peer, BgpKeepalive())
    process.receive(peer, BgpUpdate((IPv4Network("198.51.100.0/24"),), as_path=(64513, 64514)))
    assert "192.0.2.2  64513  Established  1" in session.execute("show ip bgp summary")
    assert "*>  198.51.100.0/24  192.0.2.2  64513 64514" in session.execute("show ip bgp")
    assert "neighbor 192.0.2.2 remote-as 64513" in session.execute("show running-config")
    session.execute("conf t")
    with pytest.raises(ValueError):
        session.execute("router bgp 64515")
    for command in ("router bgp 64512", "no network 10.0.0.0", "no neighbor 192.0.2.2", "exit",
                    "router ospf 1", "network 192.0.2.0 0.0.0.255 area 0", "end"):
        session.execute(command)
    assert not process.neighbors
    assert process.networks == {IPv4Network("192.0.2.0/24")}
    assert "198.51.100.0/24" not in session.execute("show ip bgp")
    for command in ("conf t", "no router bgp 64512", "end"):
        session.execute(command)
    assert session.execute("show ip bgp") == "BGP is not configured"
