from dataclasses import replace
from ipaddress import IPv4Address

import pytest

from patchpanel.core.world import NetworkInterface
from patchpanel.network.host import HostNic
from patchpanel.packets.arp import ArpReply, ArpRequest
from patchpanel.packets.dhcp import DhcpAck, DhcpDiscover, DhcpOffer, DhcpRequest
from patchpanel.packets.frame import EthernetFrame, L3Payload, UdpDatagram
from patchpanel.packets.icmp import IcmpEchoReply, IcmpEchoRequest

pytestmark = pytest.mark.v1


MAC = "02:00:00:00:00:01"
PEER = "02:00:00:00:00:02"
HOST_IP = IPv4Address("192.0.2.10")
PEER_IP = IPv4Address("192.0.2.1")
BROADCAST = "ff:ff:ff:ff:ff:ff"


def host(address: IPv4Address | None = None) -> HostNic:
    return HostNic(NetworkInterface("eth0", 1000, MAC, link_up=True), address)


def server_frame(message: DhcpOffer | DhcpAck) -> EthernetFrame:
    udp = UdpDatagram(67, 68, message)
    return EthernetFrame(PEER, BROADCAST, 0x0800, L3Payload(PEER_IP, IPv4Address("255.255.255.255"), 17, udp))


def client_packet(message: DhcpDiscover | DhcpRequest) -> L3Payload:
    udp = UdpDatagram(68, 67, message)
    return L3Payload(IPv4Address(0), IPv4Address("255.255.255.255"), 17, udp)


def test_dhcp_binds_only_after_ack_for_selected_offer() -> None:
    nic = host()
    discover = nic.start_dhcp(42)
    assert discover is not None
    assert discover == EthernetFrame(MAC, BROADCAST, 0x0800, client_packet(DhcpDiscover(42, MAC)))
    offer = DhcpOffer(42, MAC, PEER_IP, HOST_IP, 600)
    ack = DhcpAck(42, MAC, PEER_IP, HOST_IP, 600)
    nic.receive(server_frame(ack))
    assert nic.receive(server_frame(replace(offer, transaction_id=1))) is None
    assert nic.receive(server_frame(replace(offer, client_mac=PEER))) is None
    request = DhcpRequest(42, MAC, PEER_IP, HOST_IP)
    assert nic.receive(server_frame(offer)) == replace(discover, payload=client_packet(request))
    nic.receive(server_frame(replace(ack, server_id=HOST_IP)))
    assert nic.address is None
    nic.receive(server_frame(ack))
    assert (nic.address, nic.lease) == (HOST_IP, ack)


def test_arp_peers_learn_from_request_and_reply() -> None:
    client = host(HOST_IP)
    peer = HostNic(NetworkInterface("eth0", 1000, PEER, link_up=True), PEER_IP)
    request = ArpRequest(PEER_IP, PEER, HOST_IP)
    reply = client.receive(EthernetFrame(PEER, BROADCAST, 0x0806, request))
    assert reply == EthernetFrame(MAC, PEER, 0x0806, ArpReply(HOST_IP, MAC, PEER_IP, PEER))
    assert reply is not None
    assert peer.receive(reply) is None
    assert client.arp_cache == {PEER_IP: PEER}
    assert peer.arp_cache == {HOST_IP: MAC}


def test_ping_replies_only_to_local_unicast_on_an_active_link() -> None:
    nic = host(HOST_IP)
    packet = L3Payload(PEER_IP, HOST_IP, 1, IcmpEchoRequest(10, 4, b"hello"))
    frame = EthernetFrame(PEER, MAC, 0x0800, packet)
    expected = L3Payload(HOST_IP, PEER_IP, 1, IcmpEchoReply(10, 4, b"hello"))
    assert nic.receive(frame) == EthernetFrame(MAC, PEER, 0x0800, expected)
    assert nic.receive(replace(frame, destination_mac=BROADCAST)) is None
    assert nic.receive(replace(frame, payload=replace(packet, destination_ip=PEER_IP))) is None
    nic.interface.link_up = False
    assert nic.receive(frame) is None
    assert nic.start_dhcp(1) is None
