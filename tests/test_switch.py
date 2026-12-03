from dataclasses import replace

import pytest

from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.switch import Switch
from patchpanel.packets.frame import EthernetFrame, L2Payload

pytestmark = pytest.mark.v1


FRAME = EthernetFrame("02:aa:00:00:00:01", "02:aa:00:00:00:02", 0x88B5, L2Payload())


@pytest.fixture
def switch() -> Switch:
    ports = [NetworkInterface(name, 1000) for name in ("Gi1", "Gi2")]
    return Switch(PhysicalDevice("switch", "switch", "closet", interfaces=ports), aging_seconds=10)


def test_source_learning_refreshes_and_moves_before_expiring(switch: Switch) -> None:
    switch.learn(FRAME, "Gi1", now=0)
    assert switch.lookup("02-AA-00-00-00-01", now=1) == "Gi1"
    assert switch.lookup(FRAME.destination_mac, now=1) is None
    switch.learn(FRAME, "Gi1", now=8)
    assert switch.lookup(FRAME.source_mac, now=10) == "Gi1"
    switch.learn(FRAME, "Gi2", now=11)
    assert switch.lookup(FRAME.source_mac, now=20) == "Gi2"
    assert switch.lookup(FRAME.source_mac, now=21) is None


def test_same_mac_ages_independently_per_vlan(switch: Switch) -> None:
    switch.learn(replace(FRAME, vlan_id=10), "Gi1", now=0)
    switch.learn(replace(FRAME, vlan_id=20), "Gi2", now=5)
    switch.age(now=10)
    assert switch.lookup(FRAME.source_mac, now=10, vlan_id=10) is None
    assert switch.lookup(FRAME.source_mac, now=10, vlan_id=20) == "Gi2"


@pytest.mark.parametrize("mac", ["00:00:00:00:00:00", "01:00:5e:00:00:01", "ff:ff:ff:ff:ff:ff"])
def test_switch_ignores_invalid_source_addresses(switch: Switch, mac: str) -> None:
    switch.learn(replace(FRAME, source_mac=mac), "Gi1", now=0)
    assert switch.lookup(mac, now=0) is None


def test_unknown_ingress_port_cannot_move_an_entry(switch: Switch) -> None:
    switch.learn(FRAME, "Gi1", now=0)
    with pytest.raises(ValueError, match="Unknown switch port"):
        switch.learn(FRAME, "Gi3", now=1)
    assert switch.lookup(FRAME.source_mac, now=1) == "Gi1"
