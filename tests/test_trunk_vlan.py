from dataclasses import replace

import pytest

from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.switch import Switch
from patchpanel.packets.frame import EthernetFrame, L2Payload

pytestmark = pytest.mark.v1


FRAME = EthernetFrame("02:00:00:00:00:01", "ff:ff:ff:ff:ff:ff", 0x88B5, L2Payload())


@pytest.fixture
def switch() -> Switch:
    ports = [NetworkInterface(name, 1000, link_up=True) for name in ("desk", "uplink", "peer")]
    switch = Switch(PhysicalDevice("switch", "switch", "office", interfaces=ports))
    switch.add_vlan(10, "office")
    switch.set_access_vlan("desk", 10)
    switch.set_trunk("uplink", {1, 10})
    switch.set_trunk("peer", {1, 10}, native_vlan=10)
    return switch


def test_each_egress_uses_its_own_native_vlan(switch: Switch) -> None:
    tagged = replace(FRAME, vlan_id=10)
    assert switch.forward_frames(FRAME, "desk", now=0) == {"uplink": tagged, "peer": FRAME}
    assert switch.forward_frames(tagged, "uplink", now=1) == {"desk": FRAME, "peer": FRAME}
    assert switch.lookup(FRAME.source_mac, now=1, vlan_id=10) == "uplink"


@pytest.mark.parametrize("tag", [None, 0])
def test_untagged_and_priority_tagged_ingress_use_the_native_vlan(switch: Switch, tag: int | None) -> None:
    incoming = replace(FRAME, vlan_id=tag)
    assert switch.forward_frames(incoming, "peer", now=0) == {
        "desk": FRAME, "uplink": replace(FRAME, vlan_id=10),
    }


def test_allow_list_applies_to_ingress_egress_and_native_vlan(switch: Switch) -> None:
    switch.set_trunk("uplink", {1}, native_vlan=10)
    for tag in (None, 0, 10):
        assert switch.forward_frames(replace(FRAME, vlan_id=tag), "uplink", now=0) == {}
    assert switch.lookup(FRAME.source_mac, now=0, vlan_id=10) is None
    assert switch.forward(FRAME, "desk", now=1) == ("peer",)


def test_invalid_reconfiguration_preserves_trunk_and_switching_to_access_flushes_it(switch: Switch) -> None:
    tagged = replace(FRAME, vlan_id=10)
    switch.forward(tagged, "uplink", now=0)
    with pytest.raises(ValueError, match="Unknown VLAN"):
        switch.set_trunk("uplink", {10, 20})
    assert switch.lookup(FRAME.source_mac, now=1, vlan_id=10) == "uplink"
    assert switch.forward(tagged, "uplink", now=1) == ("desk", "peer")
    switch.set_access_vlan("uplink", 1)
    assert switch.lookup(FRAME.source_mac, now=2, vlan_id=10) is None
    assert switch.forward(tagged, "uplink", now=2) == ()
