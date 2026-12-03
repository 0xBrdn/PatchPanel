from dataclasses import replace
from ipaddress import IPv4Address

import pytest

from patchpanel.core.events import PortRef
from patchpanel.network.dhcp_monitor import DhcpMonitor, SuspectedDhcpStarvation, UnauthorizedDhcpServer
from patchpanel.packets.capture import CapturedFrame
from patchpanel.packets.dhcp import DhcpAck, DhcpDiscover, DhcpOffer
from patchpanel.packets.frame import EthernetFrame, L3Payload, UdpDatagram

pytestmark = pytest.mark.v1


DESK = PortRef("switch", "desk")
UPLINK = PortRef("switch", "uplink")
SERVER = IPv4Address("192.0.2.1")
CLIENT = IPv4Address("192.0.2.2")
MAC = "02:00:00:00:00:01"


@pytest.mark.parametrize("model", [DhcpOffer, DhcpAck])
def test_server_replies_are_classified_by_ingress(model: type[DhcpOffer | DhcpAck]) -> None:
    monitor = DhcpMonitor([UPLINK], client_threshold=3, window_seconds=10)
    reply = model(1, "02:00:00:00:00:02", SERVER, CLIENT, 60)
    packet = L3Payload(SERVER, CLIENT, 17, UdpDatagram(67, 68, reply))
    frame = EthernetFrame(MAC, reply.client_mac, 0x0800, packet, vlan_id=10)
    assert monitor.observe(CapturedFrame(UPLINK, frame), 0) is None
    assert monitor.observe(CapturedFrame(DESK, frame), 0) == UnauthorizedDhcpServer(DESK, 10, SERVER, MAC)


def test_starvation_indicator_counts_distinct_clients_per_port_and_vlan() -> None:
    monitor = DhcpMonitor([UPLINK], client_threshold=2, window_seconds=10)

    def capture(mac: str) -> CapturedFrame:
        udp = UdpDatagram(68, 67, DhcpDiscover(1, mac))
        packet = L3Payload(IPv4Address(0), IPv4Address("255.255.255.255"), 17, udp)
        return CapturedFrame(DESK, EthernetFrame(mac, "ff:ff:ff:ff:ff:ff", 0x0800, packet))

    first, second = capture(MAC), capture("02:00:00:00:00:02")
    assert monitor.observe(first, 0) is None
    assert monitor.observe(first, 1) is None
    assert monitor.observe(replace(second, interface=UPLINK), 2) is None
    assert monitor.observe(replace(second, frame=replace(second.frame, vlan_id=10)), 2) is None
    assert monitor.observe(second, 2) == SuspectedDhcpStarvation(DESK, None, 2)
    assert monitor.observe(second, 3) is None
    assert monitor.observe(first, 13) is None
    assert monitor.observe(second, 14) == SuspectedDhcpStarvation(DESK, None, 2)
