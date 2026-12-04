from dataclasses import replace
from ipaddress import IPv4Address

import pytest

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.session import IosSession
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.dai import DaiDrop
from patchpanel.network.host import HostNic
from patchpanel.network.switch import Switch
from patchpanel.packets.arp import ArpReply
from patchpanel.packets.frame import EthernetFrame


def test_ios_inspection_preserves_the_hosts_gateway_mapping() -> None:
    ports = [NetworkInterface(name, 1000, link_up=True) for name in ("Gi1", "Gi2", "Gi3")]
    switch = Switch(PhysicalDevice("sw", "switch", "closet", interfaces=ports))
    session = IosSession("sw", IosMode.CONFIG, switch)
    with pytest.raises(ValueError):
        session.execute("ip arp inspection vlan 1,4095")
    assert not switch.dai.vlans
    for command in ("ip arp inspection vlan 1-3", "no ip arp inspection vlan 2-3",
                    "interface Gi3", "ip arp inspection trust", "end"):
        session.execute(command)
    config = session.execute("show running-config")
    assert "ip arp inspection vlan 1\n" in config
    assert "interface Gi3\n ip arp inspection trust" in config

    host = HostNic(NetworkInterface("eth0", 1000, "02:00:00:00:00:10", link_up=True), IPv4Address("192.0.2.10"))
    gateway = IPv4Address("192.0.2.1")
    gateway_mac = "02:00:00:00:00:01"
    reply = ArpReply(gateway, gateway_mac, host.address, host.mac)
    frame = EthernetFrame(gateway_mac, host.mac, 0x0806, reply)
    host.receive(switch.forward_frames(frame, "Gi3", 0)["Gi1"])
    assert host.arp_cache[gateway] == gateway_mac

    conflicting_mac = "02:00:00:00:09:12"
    conflict = replace(frame, source_mac=conflicting_mac, payload=replace(reply, sender_mac=conflicting_mac))
    assert switch.forward_frames(conflict, "Gi2", 1) == {}
    assert switch.dai.violations[-1].reason is DaiDrop.BINDING
    assert host.arp_cache[gateway] == gateway_mac
    status = session.execute("sh ip arp insp")
    assert "Inspected VLANs: 1\n" in status
    assert ["Gi3", "trusted"] in [line.split() for line in status.splitlines()]
    assert "Inspection drops: 1" in status

    for command in ("conf t", "no ip arp inspection vlan 1", "interface Gi3", "no ip arp inspection trust", "end"):
        session.execute(command)
    assert "ip arp inspection" not in session.execute("show running-config")
