from ipaddress import IPv4Address

import pytest

from patchpanel.packets.dns import DnsQuery
from patchpanel.packets.frame import L3Payload, TcpFlag, TcpSegment, UdpDatagram

pytestmark = pytest.mark.v1


@pytest.mark.parametrize("transport", [TcpSegment, UdpDatagram])
def test_dns_over_ipv4(transport: type[TcpSegment | UdpDatagram]) -> None:
    query = DnsQuery(1, "host.example.")
    payload = transport(49152, 53, query)
    packet = L3Payload(IPv4Address("192.0.2.1"), IPv4Address("192.0.2.2"), transport.protocol, payload)

    assert packet.payload is payload
    assert payload.data is query


def test_tcp_segment_carries_sequence_numbers_and_flags() -> None:
    segment = TcpSegment(443, 49152, sequence=8, acknowledgment=3, flags=TcpFlag.SYN | TcpFlag.ACK)
    assert (segment.sequence, segment.acknowledgment, int(segment.flags)) == (8, 3, 0x12)


def test_tcp_rejects_an_oversized_sequence_number() -> None:
    with pytest.raises(ValueError, match="32 bits"):
        TcpSegment(443, 49152, sequence=2**32)


def test_ipv4_rejects_mismatched_transport_protocol() -> None:
    with pytest.raises(ValueError, match="protocol"):
        L3Payload(IPv4Address("192.0.2.1"), IPv4Address("192.0.2.2"), 6, UdpDatagram(49152, 53))
