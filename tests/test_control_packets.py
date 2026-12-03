from ipaddress import IPv4Address, IPv4Network

import pytest

from patchpanel.packets.bgp import BGP_PORT, BgpKeepalive, BgpNotification, BgpOpen, BgpUpdate
from patchpanel.packets.frame import EthernetFrame, L3Payload, TcpSegment, UdpDatagram
from patchpanel.packets.ipsec import ESP_PROTOCOL, ISAKMP_PORT, EspSummary, IsakmpSummary
from patchpanel.packets.lacp import LACP_ETHERTYPE, LACP_GROUP_MAC, LacpPdu, LacpPortInfo, LacpState


def test_bgp_messages_over_tcp() -> None:
    router = IPv4Address("192.0.2.1")
    prefix = IPv4Network("198.51.100.0/24")
    messages = (
        BgpOpen(64512, router, 90), BgpKeepalive(),
        BgpUpdate(announced=(prefix,), as_path=(64512,), next_hop=router),
        BgpUpdate(withdrawn=(prefix,)), BgpNotification(6, 0),
    )
    for message in messages:
        assert TcpSegment(49152, BGP_PORT, message).data == message
    with pytest.raises(ValueError, match="hold time"):
        BgpOpen(64512, router, 2)


def test_lacp_actor_and_partner() -> None:
    actor = LacpPortInfo("02-AA-00-00-00-01", 7, 1, LacpState.ACTIVITY | LacpState.AGGREGATION)
    partner = LacpPortInfo("02:bb:00:00:00:02", 9, 2, LacpState.AGGREGATION)
    frame = EthernetFrame(actor.system_mac, LACP_GROUP_MAC, LACP_ETHERTYPE, LacpPdu(actor, partner))
    assert actor.system_mac == "02:aa:00:00:00:01"
    assert frame.payload.partner == partner


def test_vpn_packet_layers() -> None:
    src, dst = IPv4Address("192.0.2.1"), IPv4Address("192.0.2.2")
    negotiation = IsakmpSummary(1, 0, exchange_type=2)
    assert UdpDatagram(ISAKMP_PORT, ISAKMP_PORT, negotiation).data == negotiation
    esp = EspSummary(spi=256, sequence=1)
    assert L3Payload(src, dst, ESP_PROTOCOL, esp).payload == esp
    with pytest.raises(ValueError, match="protocol"):
        L3Payload(src, dst, 17, esp)
