from ipaddress import IPv4Address

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.session import IosSession
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.switch import Switch
from patchpanel.packets.frame import L3Payload


def endpoint(name: str, local: str, peer: str, subnet: str) -> tuple[Switch, IosSession]:
    ports = [NetworkInterface(port, 1000, link_up=True) for port in ("wan", "lan")]
    device = Switch(PhysicalDevice(name, "router", "lab", interfaces=ports))
    cli = IosSession(name, IosMode.CONFIG, device)
    for command in ("crypto isakmp policy 10", "encryption aes 256", "hash sha256", "group 14", "exit",
                    f"crypto isakmp key LabKey address {peer}", "crypto ipsec transform-set TS esp-aes esp-sha-hmac",
                    "access-list 101 permit ip any any", "crypto map VPN 1 ipsec-isakmp", f"set peer {peer}",
                    "set transform-set TS", "match address 101", "exit", "interface wan",
                    f"ip address {local} 255.255.255.0", "crypto map VPN", "interface lan",
                    f"ip address {subnet}.1 255.255.255.0", "exit", f"ip route 0.0.0.0 0.0.0.0 {peer}", "end"):
        cli.execute(command)
    return device, cli


def test_site_tunnel_forwards_only_after_negotiation() -> None:
    left, cli = endpoint("left", "192.0.2.1", "192.0.2.2", "10.1.0")
    right, _ = endpoint("right", "192.0.2.2", "192.0.2.1", "10.2.0")
    packet = L3Payload(IPv4Address("10.1.0.2"), IPv4Address("10.2.0.2"), 17, b"private")
    assert left.routing.forward(packet, "lan") is None
    tunnel = left.routing.vpn.establish("wan", right.routing.vpn, "wan")
    assert tunnel and "site-to-site  UP-ACTIVE" in cli.execute("show crypto session")
    route, outer = left.routing.forward(packet, "lan")
    assert route.port_id == "wan" and outer.protocol == 50 and "private" not in repr(outer)
    route, received = right.routing.forward(outer, "wan")
    assert route.port_id == "lan" and received.payload == packet.payload
    assert right.routing.forward(outer, "wan") is None
    right.routing.vpn.disconnect(outer.source_ip)
    assert left.routing.forward(packet, "lan") is None


def test_remote_access_authenticates_and_releases_client_address() -> None:
    device, cli = endpoint("gateway", "192.0.2.1", "192.0.2.2", "10.1.0")
    for command in ("conf t", "username alice secret Example", "ip local pool VPN 10.3.0.1 10.3.0.1",
                    "crypto map VPN 2 ipsec-isakmp", "set transform-set TS", "end"):
        cli.execute(command)
    gateway = device.routing.vpn
    peer = IPv4Address("192.0.2.9")
    assert not gateway.remote_login("wan", peer, "alice", "wrong")
    session = gateway.remote_login("wan", peer, "alice", "Example")
    assert session and session.client_address == IPv4Address("10.3.0.1")
    assert "remote-access  UP-ACTIVE" in cli.execute("show crypto session")
    assert not gateway.remote_login("wan", peer + 1, "alice", "Example")
    gateway.disconnect(peer)
    assert gateway.remote_login("wan", peer + 1, "alice", "Example").client_address == session.client_address
