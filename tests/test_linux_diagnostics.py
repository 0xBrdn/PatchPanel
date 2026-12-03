from dataclasses import replace
from ipaddress import IPv4Address

import pytest

from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.cli.linux.state import ShellState
from patchpanel.core.world import NetworkInterface
from patchpanel.network.host import HostNic
from patchpanel.packets.dns import DnsRecord, DnsResponse
from patchpanel.packets.frame import EthernetFrame, L3Payload, UdpDatagram
from patchpanel.packets.icmp import IcmpTimeExceeded

pytestmark = pytest.mark.v1


def host(last: int) -> HostNic:
    port = NetworkInterface("eth0", 1000, f"02:00:00:00:00:{last:02x}", link_up=True)
    return HostNic(port, IPv4Address(f"192.0.2.{last}"))


def test_ping_and_trace_use_simulated_replies() -> None:
    local, peer = host(1), host(2)
    sent = []

    def exchange(frame):
        if isinstance(frame.payload, L3Payload):
            packet = frame.payload
            sent.append(packet.ttl)
            if packet.ttl == 1:
                error = IcmpTimeExceeded(peer.address, packet.payload)
                reply = L3Payload(IPv4Address("192.0.2.254"), local.address, 1, error)
                return EthernetFrame(peer.mac, local.mac, 0x0800, reply)
        return peer.receive(frame)

    state = ShellState("alice", "workstation")
    state.attach_interface(local, 24, exchange)
    shell = LinuxShell(state)
    assert "2 packets transmitted, 2 received" in shell.execute("ping -c 2 192.0.2.2").stdout
    assert sent == [64, 64]
    assert shell.execute("traceroute -m 5 192.0.2.2").stdout.splitlines()[1:] == [" 1  192.0.2.254", " 2  192.0.2.2"]
    assert sent[-2:] == [1, 2]
    peer.interface.link_up = False
    assert shell.execute("ping -c 1 192.0.2.2").exit_code == 1
    assert shell.execute("traceroute -m 2 203.0.113.1").stdout.endswith(" 2  *\n")
    assert shell.execute("ping -c 0 localhost").exit_code == 2


def test_dns_clients_use_simulated_server_and_match_responses() -> None:
    local, server = host(1), host(53)
    wrong_id = False

    def exchange(frame):
        packet = frame.payload
        if not isinstance(packet, L3Payload) or not isinstance(packet.payload, UdpDatagram):
            return server.receive(frame)
        udp = packet.payload
        query = udp.data
        record = DnsRecord(query.name, "A", str(server.address), 60)
        reply = DnsResponse((query.transaction_id + wrong_id) % 65536, query.name, answers=(record,))
        payload = replace(packet, source_ip=server.address, destination_ip=local.address,
                          payload=UdpDatagram(53, udp.source_port, reply))
        return EthernetFrame(server.mac, local.mac, 0x0800, payload)

    state = ShellState("alice", "workstation")
    state.attach_interface(local, 24, exchange)
    shell = LinuxShell(state)
    assert shell.execute("dig node.test").exit_code == 1
    assert shell.execute("dig @192.0.2.53 node.test +short").stdout == "192.0.2.53\n"
    state.dns_servers = (server.address,)
    assert "node.test 60 IN A 192.0.2.53" in shell.execute("dig node.test").stdout
    assert "Address: 192.0.2.53" in shell.execute("nslookup node.test").stdout
    assert "1 received" in shell.execute("ping -c 1 node.test").stdout
    wrong_id = True
    assert shell.execute("nslookup node.test").exit_code == 1
