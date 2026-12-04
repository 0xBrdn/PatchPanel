from ipaddress import IPv4Address, IPv4Network

from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.bgp import Bgp, BgpState
from patchpanel.network.router import Route, Router
from patchpanel.packets.bgp import BgpKeepalive, BgpNotification, BgpOpen, BgpUpdate

LOCAL = IPv4Address("192.0.2.1")
FIRST = LOCAL + 1
SECOND = LOCAL + 2
PREFIX = IPv4Network("198.51.100.0/24")


def establish(bgp: Bgp, address: IPv4Address, remote_as: int) -> None:
    bgp.add_neighbor(address, remote_as)
    neighbor = bgp.neighbors[address]
    assert neighbor.state == BgpState.IDLE
    bgp.start(address)
    assert neighbor.state == BgpState.CONNECT
    assert bgp.transport_ready(address, LOCAL).autonomous_system == bgp.local_as
    assert neighbor.state == BgpState.OPEN_SENT
    assert bgp.receive(address, BgpOpen(remote_as, address, 0)) == BgpKeepalive()
    assert neighbor.state == BgpState.OPEN_CONFIRM
    bgp.receive(address, BgpKeepalive())
    assert neighbor.state == BgpState.ESTABLISHED


def test_preferred_path_export_withdrawal_and_local_origination() -> None:
    port = NetworkInterface("wan", 1000, link_up=True)
    router = Router(PhysicalDevice("r1", "router", "lab", interfaces=[port]))
    router.set_address("wan", "192.0.2.1/24")
    bgp = router.bgp = Bgp(64512)
    establish(bgp, FIRST, 64513)
    establish(bgp, SECOND, 64514)
    bgp.receive(FIRST, BgpUpdate((PREFIX,), as_path=(64513, 64515)))
    bgp.receive(SECOND, BgpUpdate((PREFIX,), as_path=(64514,)))
    assert router.lookup(PREFIX[1]) == Route(PREFIX, "wan", SECOND)
    assert router.bgp_updates(FIRST) == (BgpUpdate((PREFIX,), as_path=(64512, 64514), next_hop=LOCAL),)
    assert not router.bgp_updates(FIRST)
    bgp.receive(SECOND, BgpUpdate(withdrawn=(PREFIX,)))
    assert router.lookup(PREFIX[1]) == Route(PREFIX, "wan", FIRST)
    assert router.bgp_updates(FIRST) == (BgpUpdate(withdrawn=(PREFIX,)),)
    bgp.receive(FIRST, BgpUpdate((PREFIX,), as_path=(64513, 64512)))
    assert router.lookup(PREFIX[1]) is None
    bgp.networks.add(PREFIX)
    assert not router.bgp_updates(FIRST)
    router.set_static_route(PREFIX, SECOND)
    assert router.bgp_updates(FIRST) == (BgpUpdate((PREFIX,), as_path=(64512,), next_hop=LOCAL),)
    router.set_static_route(PREFIX, None)
    assert router.bgp_updates(FIRST) == (BgpUpdate(withdrawn=(PREFIX,)),)


def test_failed_session_discards_routes_and_rejects_wrong_as() -> None:
    bgp = Bgp(64512)
    establish(bgp, FIRST, 64513)
    bgp.receive(FIRST, BgpUpdate((PREFIX,), as_path=(64513,)))
    bgp.transport_lost(FIRST)
    assert not bgp.best_paths([FIRST])
    bgp.start(FIRST)
    bgp.transport_ready(FIRST, LOCAL)
    assert bgp.receive(FIRST, BgpOpen(64514, FIRST, 0)) == BgpNotification(2, 2)
    assert bgp.neighbors[FIRST].state == BgpState.IDLE
