from ipaddress import IPv4Address

import pytest

from patchpanel.packets.frame import EthernetFrame, L2Payload, L3Payload, L4Payload

pytestmark = pytest.mark.v1


def test_frame_carries_raw_link_layer_data() -> None:
    frame = EthernetFrame("02-AA-00-00-00-01", "FF-FF-FF-FF-FF-FF", 0x88B5, L2Payload(b"hello"))

    assert frame.source_mac == "02:aa:00:00:00:01"
    assert frame.destination_mac == "ff:ff:ff:ff:ff:ff"
    assert frame.payload == L2Payload(b"hello")


def test_frame_preserves_nested_network_and_transport_payloads() -> None:
    segment = L4Payload(49152, 53, b"query")
    packet = L3Payload(IPv4Address("192.0.2.1"), IPv4Address("192.0.2.2"), 17, segment)
    frame = EthernetFrame("02:00:00:00:00:01", "02:00:00:00:00:02", 0x0800, packet)

    assert frame.payload is packet
    assert packet.payload is segment


@pytest.mark.parametrize("ethertype", [0x05FF, 0x10000])
def test_invalid_ethertype_is_rejected(ethertype: int) -> None:
    with pytest.raises(ValueError, match="EtherType"):
        EthernetFrame("02:00:00:00:00:01", "02:00:00:00:00:02", ethertype, L2Payload())


@pytest.mark.parametrize(("source", "destination"), [(-1, 0), (0, 65536)])
def test_invalid_transport_ports_are_rejected(source: int, destination: int) -> None:
    with pytest.raises(ValueError, match="ports"):
        L4Payload(source, destination)


def test_invalid_ip_protocol_is_rejected() -> None:
    with pytest.raises(ValueError, match="protocol"):
        L3Payload(IPv4Address("192.0.2.1"), IPv4Address("192.0.2.2"), 256, b"")
