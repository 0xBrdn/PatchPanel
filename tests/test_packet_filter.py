from dataclasses import replace
from ipaddress import IPv4Address

import pytest

from patchpanel.core.events import PortRef
from patchpanel.packets.arp import ArpRequest
from patchpanel.packets.capture import CaptureBuffer
from patchpanel.packets.dhcp import DhcpDiscover
from patchpanel.packets.dns import DnsQuery
from patchpanel.packets.filter import PacketFilter
from patchpanel.packets.frame import EthernetFrame, L2Payload, L3Payload, UdpDatagram

pytestmark = pytest.mark.v1


SOURCE = IPv4Address("192.0.2.1")
DESTINATION = IPv4Address("192.0.2.2")
FRAME = EthernetFrame(
    "02:aa:00:00:00:01", "02:aa:00:00:00:02", 0x0800,
    L3Payload(SOURCE, DESTINATION, 17, UdpDatagram(49152, 53, DnsQuery(1, "host.example."))),
    vlan_id=10,
)


@pytest.mark.parametrize("protocol", ["Ethernet", "IPv4", "UDP", "DNS"])
def test_filter_matches_each_encapsulated_protocol(protocol: str) -> None:
    assert PacketFilter(protocol=protocol).matches(FRAME)


def test_protocol_filter_uses_headers_and_structured_application_data() -> None:
    for number, name in [(1, "icmp"), (6, "tcp")]:
        frame = replace(FRAME, payload=L3Payload(SOURCE, DESTINATION, number, b""))
        assert PacketFilter(protocol=name).matches(frame)
        assert not PacketFilter(protocol="dns").matches(frame)
    discover = UdpDatagram(68, 67, DhcpDiscover(42, FRAME.source_mac))
    frame = replace(FRAME, payload=L3Payload(SOURCE, DESTINATION, 17, discover))
    assert PacketFilter(protocol="dhcp").matches(frame)
    assert not PacketFilter(protocol="dhcp").matches(FRAME)


def test_all_criteria_must_match_in_the_requested_direction() -> None:
    criteria = PacketFilter(
        protocol="dns", source_ip=SOURCE, destination_ip=DESTINATION,
        source_mac=FRAME.source_mac.upper().replace(":", "-"),
        destination_mac=FRAME.destination_mac, vlan_id=10,
    )
    assert criteria.matches(FRAME)
    assert not replace(criteria, source_ip=DESTINATION).matches(FRAME)
    assert not replace(criteria, destination_ip=SOURCE).matches(FRAME)
    assert not replace(criteria, source_mac=FRAME.destination_mac).matches(FRAME)
    assert not replace(criteria, destination_mac=FRAME.source_mac).matches(FRAME)
    assert not criteria.matches(replace(FRAME, vlan_id=None))


def test_address_filters_read_arp_endpoints_and_skip_addressless_frames() -> None:
    arp = ArpRequest(SOURCE, FRAME.source_mac, DESTINATION)
    criteria = PacketFilter(source_ip=SOURCE, destination_ip=DESTINATION)
    assert replace(criteria, protocol="arp").matches(replace(FRAME, ethertype=0x0806, payload=arp))
    assert not criteria.matches(replace(FRAME, ethertype=0x88B5, payload=L2Payload()))


def test_filtered_snapshot_preserves_capture_order_and_contents() -> None:
    capture = CaptureBuffer(3)
    port = PortRef("switch", "Gi1")
    capture.attach(port)
    frames = [FRAME, replace(FRAME, vlan_id=None), replace(FRAME, source_mac=FRAME.destination_mac)]
    for frame in frames:
        capture.record(port, frame)
    assert [entry.frame for entry in capture.snapshot(PacketFilter(vlan_id=10))] == frames[::2]
    assert [entry.frame for entry in capture.snapshot(PacketFilter())] == frames
