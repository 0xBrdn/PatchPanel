from dataclasses import replace

import pytest

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.session import IosSession
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.switch import Switch
from patchpanel.packets.frame import EthernetFrame, L2Payload

pytestmark = pytest.mark.v1


@pytest.fixture
def switch() -> Switch:
    ports = [NetworkInterface(name, 1000) for name in ("Gi1", "Gi2", "Gi3")]
    switch = Switch(PhysicalDevice("switch", "switch", "closet", interfaces=ports))
    switch.add_vlan(20, "unused")
    switch.add_vlan(10, "office")
    switch.set_access_vlan("Gi1", 10)
    switch.set_trunk("Gi3", {1, 10})
    return switch


def test_vlan_brief_lists_empty_vlans_and_only_access_ports(switch: Switch) -> None:
    session = IosSession("Switch", switch=switch)
    output = session.execute("sh vl br")
    assert output is not None
    assert [row.split() for row in output.splitlines()] == [
        ["VLAN", "Name", "Status", "Ports"],
        ["1", "default", "active", "Gi2"],
        ["10", "office", "active", "Gi1"],
        ["20", "unused", "active"],
    ]


def test_mac_address_table_reflects_learning_and_aging(switch: Switch) -> None:
    session = IosSession("Switch", IosMode.PRIV, switch)
    frame = EthernetFrame("02:00:00:aa:bb:01", "ff:ff:ff:ff:ff:ff", 0x88B5, L2Payload())
    switch.learn(frame, "Gi1", now=0)
    switch.learn(replace(frame, source_mac="02:00:00:00:00:02"), "Gi2", now=1)
    output = session.execute("sh mac add")
    assert output is not None
    assert [row.split() for row in output.splitlines()[1:]] == [
        ["1", "0200.0000.0002", "DYNAMIC", "Gi2"],
        ["10", "0200.00aa.bb01", "DYNAMIC", "Gi1"],
    ]
    switch.age(now=301)
    empty = session.execute("show mac address-table")
    assert empty is not None and empty.split() == ["Vlan", "Mac", "Address", "Type", "Ports"]
