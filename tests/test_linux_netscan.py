from ipaddress import IPv4Address

import pytest

from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.cli.linux.state import ListeningSocket, Service, ShellState
from patchpanel.core.world import NetworkInterface
from patchpanel.network.host import HostNic

pytestmark = pytest.mark.v1


def host(name: str, suffix: int) -> ShellState:
    state = ShellState("alice", name)
    interface = NetworkInterface("eth0", 1000, f"02:00:00:00:00:{suffix:02x}", link_up=True)
    state.attach_interface(HostNic(interface, IPv4Address(f"192.0.2.{suffix}")), 24)
    return state


def test_scan_reflects_visible_hosts_links_bind_addresses_and_service_state() -> None:
    client, server = host("client", 7), host("server", 11)
    client.visible_peers.append(server)
    shell = LinuxShell(client)
    server.listeners.append(ListeningSocket("tcp", IPv4Address("127.0.0.1"), 22, "sshd", 101))
    listener = ListeningSocket("udp", IPv4Address("0.0.0.0"), 53, "named", 102)
    server.services["dns.service"] = Service("DNS", active=True, listeners=(listener,))
    assert shell.execute("netscan -sn 192.0.2.0/24").stdout.splitlines() == [
        "client (192.0.2.7) is up", "server (192.0.2.11) is up", "2 hosts up",
    ]
    assert shell.execute("nmap -p 22,50-55 192.0.2.11").stdout.splitlines() == [
        "server (192.0.2.11) is up", "  53/udp open", "1 host up",
    ]
    assert "53/udp" not in shell.execute("netscan -p 22 192.0.2.11").stdout
    LinuxShell(server).execute("systemctl stop dns")
    assert "open" not in shell.execute("netscan 192.0.2.11").stdout
    server.interfaces["eth0"][0].interface.link_up = False
    assert shell.execute("netscan 192.0.2.11").stdout == "0 hosts up\n"


def test_inventory_query_reads_only_declared_peers_without_sending_frames() -> None:
    client, server = host("client", 7), host("server", 11)
    client.exchanges["eth0"] = lambda frame: pytest.fail("Inventory queries must not send frames")
    shell = LinuxShell(client)
    assert shell.execute("netscan 192.0.2.11").stdout == "0 hosts up\n"
    client.visible_peers.append(server)
    assert shell.execute("netscan 192.0.2.11").stdout == "server (192.0.2.11) is up\n1 host up\n"


@pytest.mark.parametrize("args", ["", "bad", "-p 80-1 192.0.2.1", "-p 65536 192.0.2.1", "-sn -p 53 192.0.2.1"])
def test_invalid_scan_arguments(args: str) -> None:
    result = LinuxShell(host("client", 7)).execute(f"netscan {args}")
    assert result.exit_code == 2 and result.stderr and not result.stdout
