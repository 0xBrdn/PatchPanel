from dataclasses import replace
from ipaddress import IPv4Address, IPv4Network

from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.nat import Nat
from patchpanel.network.router import Router
from patchpanel.packets.frame import L3Payload, TcpSegment, UdpDatagram

LOCAL = IPv4Address("10.0.0.2")
PUBLIC = IPv4Address("192.0.2.1")
REMOTE = IPv4Address("192.0.2.9")
SOURCE = IPv4Network("10.0.0.0/24")
PACKET = L3Payload(LOCAL, REMOTE, 17, UdpDatagram(4500, 53))


def test_static_and_dynamic_addresses_remain_exclusive() -> None:
    nat = Nat()
    second = PUBLIC + 1
    nat.add_static(LOCAL, PUBLIC)
    nat.add_pool(SOURCE, [PUBLIC, second])
    assert nat.outbound(PACKET).source_ip == PUBLIC
    client = replace(PACKET, source_ip=LOCAL + 1)
    assert nat.outbound(client).source_ip == second
    assert nat.outbound(replace(client, source_ip=LOCAL + 2)) is None
    reply = replace(PACKET, source_ip=REMOTE, destination_ip=second)
    assert nat.inbound(reply).destination_ip == client.source_ip
    nat.release(client.source_ip)
    assert nat.inbound(reply) is None
    assert nat.outbound(replace(client, source_ip=LOCAL + 2)).source_ip == second


def test_pat_collision_and_return_route_to_inside() -> None:
    ports = [NetworkInterface(name, 1000, link_up=True) for name in ("lan", "wan")]
    router = Router(PhysicalDevice("r1", "router", "closet", interfaces=ports))
    router.set_address("lan", "10.0.0.1/24")
    router.set_address("wan", "192.0.2.1/24")
    router.nat.interfaces.update(lan="inside", wan="outside")
    router.nat.add_pool(SOURCE, [PUBLIC], overload=True)
    for local, port in ((LOCAL, 4500), (LOCAL + 1, 1024)):
        outgoing = replace(PACKET, source_ip=local)
        route, translated = router.forward(outgoing, "lan")
        assert route.port_id == "wan"
        assert translated == L3Payload(PUBLIC, REMOTE, 17, UdpDatagram(port, 53), ttl=63)
        assert router.forward(outgoing, "lan")[1] == translated
        reply = L3Payload(REMOTE, PUBLIC, 17, UdpDatagram(53, port))
        route, received = router.forward(reply, "wan")
        assert route.port_id == "lan"
        assert received == L3Payload(REMOTE, local, 17, UdpDatagram(53, 4500), ttl=63)
    tcp = L3Payload(LOCAL + 1, REMOTE, 6, TcpSegment(4500, 443))
    assert router.forward(tcp, "lan")[1].payload.source_port == 4500
    assert len(router.nat.translations) == 3
