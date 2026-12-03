from ipaddress import IPv4Address

import pytest

from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.cli.linux.state import ListeningSocket, ShellState
from patchpanel.core.world import NetworkInterface
from patchpanel.network.host import HostNic
from patchpanel.packets.dhcp import DhcpAck

pytestmark = pytest.mark.v1


def test_ip_reads_live_interface_route_and_neighbor_state() -> None:
    state = ShellState("alice", "host")
    shell = LinuxShell(state)
    nic = NetworkInterface("eth0", 1000, "02:00:00:00:00:01", link_up=True)
    address = IPv4Address("192.0.2.7")
    gateway = IPv4Address("192.0.2.1")
    host = HostNic(nic, address)
    state.attach_interface(host, 24)
    for option in ("-s", "--show"):
        assert shell.execute(f"macchanger {option} eth0").stdout == f"Current MAC: {host.mac}\n"
    assert shell.execute("macchanger --show missing").exit_code == 1
    host.lease = DhcpAck(1, host.mac, gateway, address, 600, gateway)
    host.arp_cache[gateway] = "02:00:00:00:00:02"
    assert "inet 192.0.2.7/24" in shell.execute("ip a").stdout
    assert shell.execute("ip r").stdout.splitlines() == [
        "default via 192.0.2.1 dev eth0 proto dhcp",
        "192.0.2.0/24 dev eth0 proto kernel scope link src 192.0.2.7",
    ]
    assert "192.0.2.1 dev eth0 lladdr 02:00:00:00:00:02" in shell.execute("ip neigh").stdout
    nic.link_up = False
    assert "state DOWN" in shell.execute("ip a | grep eth0").stdout
    assert shell.execute("ip route").stdout == ""
    host.arp_cache.clear()
    assert shell.execute("ip neigh").stdout == ""
    assert shell.execute("ip bogus").exit_code != 0


def test_ss_lists_simulated_listeners_and_filters_by_transport() -> None:
    state = ShellState("root", "server")
    shell = LinuxShell(state)
    wildcard = IPv4Address("0.0.0.0")
    state.listeners.extend([
        ListeningSocket("tcp", wildcard, 22, "sshd", 101),
        ListeningSocket("udp", wildcard, 53, "named", 102),
    ])
    output = shell.execute("ss -tulnp").stdout
    assert 'tcp LISTEN 0 0 0.0.0.0:22' in output and '"sshd",pid=101' in output
    assert 'udp UNCONN 0 0 0.0.0.0:53' in output and '"named",pid=102' in output
    udp = shell.execute("ss -u -ln").stdout
    assert "udp UNCONN" in udp and "tcp" not in udp and "named" not in udp
    assert shell.execute("ss -z").exit_code != 0
