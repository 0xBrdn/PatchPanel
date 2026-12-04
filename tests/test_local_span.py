from dataclasses import replace

import pytest

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.session import IosSession
from patchpanel.core.events import PortRef
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.switch import Switch
from patchpanel.packets.frame import EthernetFrame, L2Payload


def test_ios_span_captures_rx_and_tagged_tx_at_the_destination() -> None:
    ports = [NetworkInterface(name, 1000, link_up=True) for name in ("Gi1", "Gi2", "Gi3")]
    switch = Switch(PhysicalDevice("sw", "switch", "closet", interfaces=ports))
    switch.add_vlan(10, "users")
    switch.set_access_vlan("Gi1", 10)
    switch.set_trunk("Gi2", [10])
    ios = IosSession("sw", IosMode.CONFIG, switch)
    for command in ("monitor session 1 source interface Gi1 rx", "monitor session 1 source interface Gi2 tx",
                    "monitor session 1 destination interface Gi3"):
        ios.execute(command)
    with pytest.raises(ValueError):
        ios.execute("monitor session 2 source interface Gi3")
    ios.execute("end")
    assert "Source: Gi2 (tx)" in ios.execute("show monitor session 1")
    assert "monitor session 1 destination interface Gi3" in ios.execute("show running-config")
    frame = EthernetFrame("02:00:00:00:00:01", "ff:ff:ff:ff:ff:ff", 0x88B5, L2Payload(b"sample"))
    tagged = replace(frame, vlan_id=10)
    assert switch.forward_frames(frame, "Gi1", 0) == {"Gi2": tagged}
    assert switch.forward(tagged, "Gi2", 1) == ("Gi1",)
    capture = switch.span.sessions[1].capture
    assert [(entry.interface, entry.frame) for entry in capture.snapshot()] == [
        (PortRef("sw", "Gi3"), frame), (PortRef("sw", "Gi3"), tagged),
    ]
    assert not switch.forward(frame, "Gi3", 2)
    ios.execute("conf t")
    ios.execute("no monitor session 1")
    switch.forward(frame, "Gi1", 3)
    assert len(capture.snapshot()) == 2
    assert switch.forward(frame, "Gi3", 4) == ()
    ios.execute("end")
    assert ios.execute("show monitor session") == "No matching SPAN sessions"
