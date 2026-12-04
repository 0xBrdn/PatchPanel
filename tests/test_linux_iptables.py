from ipaddress import IPv4Address

from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.cli.linux.state import ShellState
from patchpanel.core.world import NetworkInterface
from patchpanel.network.host import HostNic
from patchpanel.packets.frame import EthernetFrame, L3Payload
from patchpanel.packets.icmp import IcmpEchoReply, IcmpEchoRequest, IcmpUnreachable


def nic(name: str, suffix: int, address: str) -> HostNic:
    return HostNic(NetworkInterface(name, 1000, f"02:00:00:00:00:{suffix:02x}", link_up=True), IPv4Address(address))


def test_stateful_host_filter_and_cli_edits() -> None:
    local = nic("eth0", 1, "192.0.2.1")
    peer = nic("eth1", 2, "192.0.2.2")
    state = ShellState("alice", "local")
    state.attach_interface(local, 24, peer.receive)
    shell = LinuxShell(state)
    assert shell.execute("iptables -F").exit_code
    for cmd in ("-P INPUT DROP", "-A INPUT -m state --state ESTABLISHED -j ACCEPT"):
        assert not shell.execute("sudo iptables " + cmd).exit_code
    assert not shell.execute("ping -c 1 192.0.2.2").exit_code
    assert "ESTABLISHED" in shell.execute("sudo iptables -L INPUT").stdout
    assert not shell.execute("sudo iptables -D INPUT 1").exit_code
    assert shell.execute("ping -c 1 192.0.2.2").exit_code
    shell.execute("sudo iptables -A OUTPUT -p icmp -j DROP")
    previous = state.captures["eth0"].snapshot()
    assert shell.execute("ping -c 1 192.0.2.2").exit_code
    assert state.captures["eth0"].snapshot() == previous
    assert not shell.execute("sudo iptables -F").exit_code
    assert not state.iptables.rules["OUTPUT"]


def test_transit_uses_forward_chain_and_returns_rejection() -> None:
    state = ShellState("root", "gateway")
    inside = nic("lan", 1, "192.0.2.1")
    outside = nic("wan", 2, "198.51.100.1")
    peer = nic("eth0", 3, "198.51.100.2")
    state.attach_interface(inside, 24)
    state.attach_interface(outside, 24, peer.receive)
    state.ip_forward = True
    packet = L3Payload(IPv4Address("192.0.2.9"), peer.address, 1, IcmpEchoRequest(1, 1))
    frame = EthernetFrame("02:00:00:00:00:09", inside.mac, 0x0800, packet)
    shell = LinuxShell(state)
    shell.execute("iptables -P INPUT DROP; iptables -P OUTPUT DROP")
    assert isinstance(inside.receive(frame).payload.payload, IcmpEchoReply)
    shell.execute("iptables -A FORWARD -d 198.51.100.0/24 -j REJECT")
    assert isinstance(inside.receive(frame).payload.payload, IcmpUnreachable)
    shell.execute("iptables -F FORWARD; iptables -P FORWARD DROP")
    assert inside.receive(frame) is None
