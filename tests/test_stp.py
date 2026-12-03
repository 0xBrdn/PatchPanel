from dataclasses import replace

import pytest

from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.switch import StpState, Switch
from patchpanel.packets.frame import EthernetFrame, L2Payload

pytestmark = pytest.mark.v1


BROADCAST = EthernetFrame("02:00:00:00:00:01", "ff:ff:ff:ff:ff:ff", 0x88B5, L2Payload())


def make_switch(name: str) -> Switch:
    ports = [NetworkInterface(port, 1000, link_up=True) for port in ("host", "main", "backup")]
    return Switch(PhysicalDevice(name, "switch", "office", interfaces=ports))


def test_blocking_one_end_of_a_redundant_link_breaks_the_broadcast_loop() -> None:
    left = make_switch("left")
    right = make_switch("right")
    right.set_stp_state("backup", StpState.BLOCKING)

    copies = left.forward_frames(BROADCAST, "host", now=0)
    assert set(copies) == {"main", "backup"}
    assert right.forward(copies["main"], "main", now=0) == ("host",)
    assert right.forward(copies["backup"], "backup", now=0) == ()
    assert right.lookup(BROADCAST.source_mac, now=0) == "main"


def test_blocking_flushes_port_learning_and_forwarding_restores_it() -> None:
    switch = make_switch("office")
    other = replace(BROADCAST, source_mac="02:00:00:00:00:02")
    assert switch.stp_state("backup") is StpState.FORWARDING
    switch.learn(other, "main", now=0)
    switch.learn(BROADCAST, "backup", now=0)
    switch.set_stp_state("backup", StpState.BLOCKING)
    switch.learn(BROADCAST, "backup", now=1)
    assert switch.stp_state("backup") is StpState.BLOCKING
    assert switch.lookup(BROADCAST.source_mac, now=1) is None
    assert switch.lookup(other.source_mac, now=1) == "main"

    switch.set_stp_state("backup", StpState.FORWARDING)
    assert switch.forward(BROADCAST, "backup", now=2) == ("host", "main")
    assert switch.lookup(BROADCAST.source_mac, now=2) == "backup"
