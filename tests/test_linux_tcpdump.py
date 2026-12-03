from ipaddress import IPv4Address

import pytest

from patchpanel.cli.linux.parser import CommandResult, LinuxShell
from patchpanel.cli.linux.state import ShellState
from patchpanel.core.world import NetworkInterface
from patchpanel.network.host import HostNic
from patchpanel.packets.frame import EthernetFrame, L3Payload, UdpDatagram

pytestmark = pytest.mark.v1


def test_tcpdump_reads_only_the_requested_simulated_interface() -> None:
    state = ShellState("alice", "host")
    local = HostNic(NetworkInterface("eth0", 1000, "02:00:00:00:00:01", link_up=True), IPv4Address("192.0.2.1"))
    peer = HostNic(NetworkInterface("eth1", 1000, "02:00:00:00:00:02", link_up=True), IPv4Address("192.0.2.2"))
    state.attach_interface(local, 24, peer.receive)
    idle = HostNic(NetworkInterface("eth1", 1000, "02:00:00:00:00:03"))
    state.attach_interface(idle, 24)
    shell = LinuxShell(state)
    assert shell.execute("ping -c 1 192.0.2.2").exit_code == 0
    assert len(shell.execute("tcpdump -i eth0").stdout.splitlines()) == 4
    assert shell.execute("tcpdump -i eth0 'icmp and src host 192.0.2.2'") == CommandResult(
        "IP 192.0.2.2 > 192.0.2.1: ICMP\n"
    )
    assert len(shell.execute("tcpdump -i eth0 arp host 192.0.2.1 | grep ARP").stdout.splitlines()) == 2
    assert shell.execute("tcpdump -i eth1") == CommandResult()
    data = L3Payload(local.address, peer.address, 17, UdpDatagram(1024, 53))
    state.exchanges["eth0"](EthernetFrame(local.mac, peer.mac, 0x0800, data, vlan_id=10))
    assert "UDP" in shell.execute("tcpdump -i eth0 vlan 10 and udp dst port 53").stdout
    assert shell.execute("tcpdump -i eth0 src port 53") == CommandResult()
    for args in ("-i missing", "-i eth0 nonsense", "-i eth0 host", "-i eth0 tcp and", "-i eth0 port 70000"):
        result = shell.execute(f"tcpdump {args}")
        assert result.exit_code == 1 and result.stderr and not result.stdout
