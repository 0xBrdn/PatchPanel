from dataclasses import replace

import pytest

from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.switch import Switch
from patchpanel.packets.frame import EthernetFrame, L2Payload

pytestmark = pytest.mark.v1


FRAME = EthernetFrame("02:00:00:00:00:01", "ff:ff:ff:ff:ff:ff", 0x88B5, L2Payload())


@pytest.fixture
def switch() -> Switch:
    ports = [NetworkInterface(name, 1000, link_up=True) for name in ("a", "b", "c")]
    switch = Switch(PhysicalDevice("switch", "switch", "office", interfaces=ports))
    switch.add_vlan(10, "office")
    switch.set_access_vlan("a", 10)
    switch.set_access_vlan("b", 10)
    return switch


@pytest.mark.parametrize("tag", [None, 0])
def test_access_ingress_classifies_and_egress_removes_tags(switch: Switch, tag: int | None) -> None:
    assert switch.forward_frames(replace(FRAME, vlan_id=tag), "a", now=0) == {"b": FRAME}
    assert switch.lookup(FRAME.source_mac, now=0, vlan_id=10) == "a"
    assert switch.lookup(FRAME.source_mac, now=0) is None


def test_tagged_traffic_is_dropped_before_learning(switch: Switch) -> None:
    assert switch.forward(replace(FRAME, vlan_id=10), "c", now=0) == ()
    assert switch.lookup(FRAME.source_mac, now=0, vlan_id=10) is None


def test_reassigning_a_port_flushes_stale_entries(switch: Switch) -> None:
    switch.forward(FRAME, "a", now=0)
    switch.set_access_vlan("a", 1)
    assert switch.lookup(FRAME.source_mac, now=1, vlan_id=10) is None
    assert switch.forward(FRAME, "a", now=1) == ("c",)


def test_vlan_database_rejects_reserved_and_missing_vlans(switch: Switch) -> None:
    assert switch.vlans == {1: "default", 10: "office"}
    for reserved in (0, 4095):
        with pytest.raises(ValueError, match="VLAN ID"):
            switch.add_vlan(reserved, "invalid")
    with pytest.raises(ValueError, match="Unknown VLAN"):
        switch.set_access_vlan("a", 20)
    assert switch.forward(FRAME, "a", now=0) == ("b",)
