from dataclasses import replace

from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.lacp import ChannelMode, MemberState
from patchpanel.network.switch import Switch
from patchpanel.packets.frame import EthernetFrame, L2Payload


def make_switch(name: str, mode: ChannelMode) -> Switch:
    ports = [NetworkInterface(port, 1000, link_up=True) for port in ("edge", "Gi1", "Gi2")]
    switch = Switch(PhysicalDevice(name, "switch", "closet", interfaces=ports))
    for port in ("Gi1", "Gi2"):
        switch.port_channels.configure(port, 1, mode)
    return switch


def test_negotiation_and_expiry() -> None:
    left = make_switch("left", ChannelMode.ACTIVE)
    right = make_switch("right", ChannelMode.PASSIVE)
    assert right.port_channels.advertisement("Gi1", 0) is None
    for sender, receiver in ((left, right), (right, left), (left, right)):
        frame = sender.port_channels.advertisement("Gi1", 0)
        assert frame is not None
        assert receiver.forward(frame, "Gi1", 0) == ()
    for switch in (left, right):
        assert switch.port_channels.state("Gi1", 0) == MemberState.BUNDLED
        assert switch.port_channels.state("Gi2", 0) == MemberState.WAITING
        assert switch.port_channels.state("Gi1", 90) == MemberState.WAITING


def test_flood_hash_and_known_unicast_failover() -> None:
    switch = make_switch("local", ChannelMode.ON)
    flood = EthernetFrame("02:00:00:00:00:01", "ff:ff:ff:ff:ff:ff", 0x88B5, L2Payload())
    paths = set()
    for index in range(16):
        frame = replace(flood, source_mac=f"02:00:00:00:01:{index:02x}")
        path = switch.forward(frame, "edge", 0)
        assert len(path) == 1
        assert switch.forward(frame, "edge", 1) == path
        paths.update(path)
    assert paths == {"Gi1", "Gi2"}
    assert switch.forward(flood, "Gi1", 2) == ("edge",)
    switch.device.interfaces[1].link_up = False
    assert switch.port_channels.state("Gi1", 3) == MemberState.DOWN
    reply = replace(flood, source_mac="02:00:00:00:00:02", destination_mac=flood.source_mac)
    assert switch.forward(reply, "edge", 3) == ("Gi2",)
    switch.device.interfaces[2].link_up = False
    assert not switch.forward(reply, "edge", 4)
