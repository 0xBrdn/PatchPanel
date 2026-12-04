from ipaddress import IPv4Address

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.session import IosSession
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.management import IF_ENTRY, SNMP_TRAPS
from patchpanel.network.switch import Switch
from patchpanel.packets.frame import EthernetFrame, L2Payload, L3Payload, UdpDatagram
from patchpanel.packets.snmp import SnmpGet

HOST = IPv4Address("192.0.2.9")


def test_ios_agents_emit_filtered_logs_link_traps_and_interface_counts() -> None:
    switch = Switch(PhysicalDevice("sw", "switch", "lab", interfaces=[
        NetworkInterface(name, 1000, link_up=True) for name in ("Gi1", "Gi2")
    ]))
    ios = IosSession("sw", IosMode.CONFIG, switch)
    for command in ("logging host 192.0.2.9", "logging trap warnings", "snmp-server community ReadKey ro",
                    "snmp-server host 192.0.2.9 version 2c TrapKey", "interface Gi1",
                    "ip address 192.0.2.1 255.255.255.0", "shutdown", "no shutdown", "end"):
        ios.execute(command)
    agent = switch.management
    assert "Gi1 changed state to down" in ios.execute("show logging")
    assert [udp.data.trap_oid for _, udp in agent.outbox] == [SNMP_TRAPS + (3,), SNMP_TRAPS + (4,)]
    agent.log(4, "Interface warning")
    host, udp = agent.outbox.pop()
    assert (host, udp.destination_port, udp.data.severity) == (HOST, 514, 4)
    agent.outbox.clear()
    frame = EthernetFrame("02:00:00:00:00:01", "02:00:00:00:00:02", 0x88B5, L2Payload())
    switch.forward(frame, "Gi1", 1)
    for community in ("wrong", "ReadKey"):
        request = SnmpGet(community, 12, (IF_ENTRY + (11, 1), IF_ENTRY + (17, 2)))
        switch.routing.forward(L3Payload(HOST, IPv4Address("192.0.2.1"), 17, UdpDatagram(4500, 161, request)), "Gi1")
    assert len(agent.outbox) == 1
    host, reply = agent.outbox.pop()
    assert (host, reply.destination_port, reply.data.request_id) == (HOST, 4500, 12)
    assert [binding.value for binding in reply.data.bindings] == [3, 1]
    assert "snmp-server host 192.0.2.9 version 2c TrapKey" in ios.execute("show running-config")
