from dataclasses import replace
from ipaddress import IPv4Address

import pytest

from patchpanel.core.world import NetworkInterface
from patchpanel.network.dhcp import DhcpServer
from patchpanel.network.host import HostNic
from patchpanel.packets.dhcp import DhcpOffer, DhcpRequest
from patchpanel.packets.frame import EthernetFrame, L3Payload, UdpDatagram

pytestmark = pytest.mark.v1


SERVER = IPv4Address("192.0.2.1")
ADDRESS = IPv4Address("192.0.2.10")
DNS = IPv4Address("192.0.2.53")


def client(mac: str) -> HostNic:
    return HostNic(NetworkInterface("eth0", 1000, mac, link_up=True))


def test_client_acquires_options_and_expired_lease_returns_to_pool() -> None:
    server = DhcpServer(SERVER, "02:00:00:00:00:01", [SERVER, DNS, ADDRESS],
                        gateway=SERVER, dns_servers=[DNS], lease_seconds=10)
    first = client("02:00:00:00:00:02")
    second = client("02:00:00:00:00:03")
    discover = first.start_dhcp(42)
    waiting = second.start_dhcp(17)
    assert discover is not None and waiting is not None
    offer = server.receive(discover, now=0)
    assert offer is not None
    assert server.receive(waiting, now=0) is None
    request = first.receive(offer)
    assert request is not None
    ack = server.receive(request, now=1)
    assert ack is not None
    first.receive(ack)
    assert first.address == ADDRESS
    assert first.lease is not None
    assert (first.lease.gateway, first.lease.dns_servers) == (SERVER, (DNS,))
    assert server.leases(now=1)[first.mac].expires_at == 11
    assert server.receive(waiting, now=10) is None
    assert server.receive(waiting, now=11) is not None
    assert not server.leases(now=11)


def test_requests_must_match_an_unexpired_reservation() -> None:
    host = client("02:00:00:00:00:02")
    server = DhcpServer(SERVER, "02:00:00:00:00:01", [ADDRESS])
    discover = host.start_dhcp(5)
    assert discover is not None
    offer = server.receive(discover, now=0)
    assert offer is not None
    assert server.receive(discover, now=1) == offer
    request = host.receive(offer)
    assert request is not None and isinstance(request.payload, L3Payload)
    udp = request.payload.payload
    assert isinstance(udp, UdpDatagram) and isinstance(udp.data, DhcpRequest)
    for invalid in [replace(udp.data, transaction_id=6), replace(udp.data, requested_ip=DNS)]:
        packet = replace(request.payload, payload=replace(udp, data=invalid))
        assert server.receive(replace(request, payload=packet), now=2) is None
    assert server.receive(request, now=61) is None
    assert not server.leases(now=61)


def test_two_outstanding_offers_use_different_addresses() -> None:
    pool = [ADDRESS, IPv4Address("192.0.2.11")]
    server = DhcpServer(SERVER, "02:00:00:00:00:01", pool)
    assignments = []
    for mac in ["02:00:00:00:00:02", "02:00:00:00:00:03"]:
        discover = client(mac).start_dhcp(1)
        assert discover is not None
        offer = server.receive(discover, now=0)
        assert isinstance(offer, EthernetFrame) and isinstance(offer.payload, L3Payload)
        udp = offer.payload.payload
        assert isinstance(udp, UdpDatagram) and isinstance(udp.data, DhcpOffer)
        assignments.append(udp.data.client_ip)
    assert assignments == pool
