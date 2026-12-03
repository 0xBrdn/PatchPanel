import pytest

from patchpanel.core.events import PortRef
from patchpanel.packets.capture import CaptureBuffer, CapturedFrame
from patchpanel.packets.frame import EthernetFrame, L2Payload

pytestmark = pytest.mark.v1


def frame(data: bytes) -> EthernetFrame:
    return EthernetFrame("02:00:00:00:00:01", "ff:ff:ff:ff:ff:ff", 0x88B5, L2Payload(data))


def test_capture_follows_the_attached_interface() -> None:
    capture = CaptureBuffer(8)
    left, right = PortRef("left", "eth0"), PortRef("right", "eth0")
    packet = frame(b"hello")
    capture.record(left, packet)
    capture.attach(left)
    capture.record(right, packet)
    capture.record(left, packet)
    capture.attach(right)
    capture.record(left, packet)
    capture.record(right, packet)
    capture.detach()
    capture.record(right, packet)

    assert capture.snapshot() == (CapturedFrame(left, packet), CapturedFrame(right, packet))


def test_overflow_evicts_the_oldest_frame_without_changing_previous_snapshots() -> None:
    capture = CaptureBuffer(2)
    port = PortRef("switch", "Gi1")
    capture.attach(port)
    first, second, third = frame(b"1"), frame(b"2"), frame(b"3")
    capture.record(port, first)
    capture.record(port, second)
    before = capture.snapshot()
    capture.record(port, third)

    assert before == (CapturedFrame(port, first), CapturedFrame(port, second))
    assert capture.snapshot() == (CapturedFrame(port, second), CapturedFrame(port, third))


@pytest.mark.parametrize("capacity", [0, -1])
def test_capture_requires_positive_capacity(capacity: int) -> None:
    with pytest.raises(ValueError, match="capacity"):
        CaptureBuffer(capacity)
