import pytest

from patchpanel.core.cabling import Cabling, EthernetCable, PortRef
from patchpanel.core.clock import SimClock
from patchpanel.core.events import LinkStateChanged
from patchpanel.core.gadgets.lan_tap import LanTap
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.packets.capture import CaptureBuffer
from patchpanel.packets.frame import EthernetFrame, L2Payload


def test_splice_flaps_once_then_forwards_in_both_directions() -> None:
    devices = [PhysicalDevice(name, "host", "office", interfaces=[NetworkInterface("eth0", 100)])
               for name in ("left", "right", "monitor")]
    wiring = Cabling(devices=devices)
    left, right, monitor = (PortRef(device.id, "eth0") for device in devices)
    cable = EthernetCable("patch")
    for port in (left, right):
        wiring.plug(cable, port)
    clock = SimClock()
    changes: list[LinkStateChanged] = []
    wiring.events.subscribe(LinkStateChanged, changes.append)
    capture = CaptureBuffer(4)
    capture.attach(monitor)
    tap = LanTap("tap", monitor, capture)
    frame = EthernetFrame("02:00:00:00:00:01", "02:00:00:00:00:02", 0x0800, L2Payload(b"sample"), 20)
    wiring.splice_tap(cable, tap, clock)
    assert wiring.transmit(left, frame) is None
    with pytest.raises(ValueError, match="already in use"):
        wiring.splice_tap(cable, tap, clock)
    assert capture.snapshot() == ()
    clock.advance()
    assert changes == [LinkStateChanged(port, state) for state in (False, True) for port in (left, right)]
    assert wiring.transmit(left, frame) == right
    assert wiring.transmit(right, frame) == left
    header = EthernetFrame(frame.source_mac, frame.destination_mac, frame.ethertype, L2Payload(), 20)
    assert [(entry.interface, entry.frame) for entry in capture.snapshot()] == [(monitor, header)] * 2
    assert frame.payload == L2Payload(b"sample")
    wiring.unplug(cable, right)
    assert wiring.transmit(left, frame) is None
    assert len(capture.snapshot()) == 2
