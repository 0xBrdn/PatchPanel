from dataclasses import replace

import pytest

from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.switch import Switch
from patchpanel.packets.frame import EthernetFrame, L2Payload

pytestmark = pytest.mark.v1


FRAME = EthernetFrame("02:00:00:00:00:01", "02:00:00:00:00:02", 0x88B5, L2Payload())
REPLY = replace(FRAME, source_mac=FRAME.destination_mac, destination_mac=FRAME.source_mac)


@pytest.fixture
def switch() -> Switch:
    ports = [NetworkInterface(name, 1000, link_up=True) for name in ("Gi1", "Gi2", "Gi3")]
    ports.extend([
        NetworkInterface("disabled", 1000, admin_up=False, link_up=True),
        NetworkInterface("disconnected", 1000),
    ])
    return Switch(PhysicalDevice("switch", "switch", "office", interfaces=ports), aging_seconds=10)


def test_unknown_unicast_floods_and_reply_uses_learned_port(switch: Switch) -> None:
    assert switch.forward(FRAME, "Gi1", now=0) == ("Gi2", "Gi3")
    assert switch.forward(REPLY, "Gi2", now=1) == ("Gi1",)
    assert switch.forward(FRAME, "Gi1", now=11) == ("Gi2", "Gi3")


def test_broadcast_floods_and_learns_its_source(switch: Switch) -> None:
    broadcast = replace(FRAME, destination_mac="ff:ff:ff:ff:ff:ff")
    assert switch.forward(broadcast, "Gi2", now=0) == ("Gi1", "Gi3")
    assert switch.forward(REPLY, "Gi1", now=1) == ("Gi2",)


def test_known_destination_on_ingress_or_inactive_port_is_filtered(switch: Switch) -> None:
    switch.forward(FRAME, "Gi1", now=0)
    assert switch.forward(REPLY, "Gi1", now=1) == ()
    switch.device.interfaces[0].link_up = False
    assert switch.forward(REPLY, "Gi2", now=2) == ()


@pytest.mark.parametrize("port", ["disabled", "disconnected"])
def test_inactive_ingress_neither_learns_nor_forwards(switch: Switch, port: str) -> None:
    assert switch.forward(FRAME, port, now=0) == ()
    assert switch.lookup(FRAME.source_mac, now=0) is None
