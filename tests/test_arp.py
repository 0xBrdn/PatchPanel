from ipaddress import IPv4Address

import pytest

from patchpanel.packets.arp import ArpReply, ArpRequest
from patchpanel.packets.frame import EthernetFrame

pytestmark = pytest.mark.v1


def test_arp_request_and_reply_in_ethernet_frames() -> None:
    host = IPv4Address("192.0.2.1")
    peer = IPv4Address("192.0.2.2")
    request = ArpRequest(host, "02-AA-00-00-00-01", peer)
    broadcast = EthernetFrame(request.sender_mac, "ff:ff:ff:ff:ff:ff", 0x0806, request)
    assert broadcast.payload == request
    assert request.opcode == 1
    assert request.target_mac == "00:00:00:00:00:00"
    assert request.sender_mac == "02:aa:00:00:00:01"

    reply = ArpReply(peer, "02:aa:00:00:00:02", host, request.sender_mac)
    unicast = EthernetFrame(reply.sender_mac, reply.target_mac, 0x0806, reply)
    assert unicast.payload == reply
    assert unicast.destination_mac == broadcast.source_mac
    assert reply.opcode == 2


def test_arp_reply_rejects_malformed_target_mac() -> None:
    with pytest.raises(ValueError, match="MAC address"):
        ArpReply(IPv4Address("192.0.2.2"), "02:00:00:00:00:02", IPv4Address("192.0.2.1"), "bad")
