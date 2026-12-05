import pytest

pygame = pytest.importorskip("pygame")

from patchpanel.core.events import PortRef
from patchpanel.packets.frame import EthernetFrame, L2Payload
from patchpanel.ui.packet_inspector import PacketInspector, frame_details
from patchpanel.ui.room_map import example_map

pytestmark = pytest.mark.v1


def test_filter_and_selection_follow_live_capture():
    layout = example_map()
    inspector = PacketInspector(layout)
    port = PortRef("desk-pc", "eth0")
    buffer = layout.linux_hosts["desk-pc"].captures["eth0"]
    frame = EthernetFrame("02:00:00:00:00:01", "ff:ff:ff:ff:ff:ff", 0x0806, L2Payload(b"ABC"), 7)
    buffer.record(port, frame)
    inspector.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_a, unicode="arp and vlan 7"))
    assert inspector.rows()[0].frame is frame
    inspector.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UP))
    buffer.record(port, frame)
    assert inspector.index(inspector.rows()) == 0
    inspector.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_END))
    assert inspector.index(inspector.rows()) == 1
    assert frame_details(frame)[0].endswith("81 00 00 07 08 06")
    assert frame_details(frame)[-1].endswith("41 42 43")
    inspector.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_x, unicode="x"))
    assert inspector.error
    inspector.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_BACKSPACE))
    assert not inspector.error


def test_follow_stream_includes_reverse_direction_and_restores_filter():
    from ipaddress import IPv4Address
    from patchpanel.packets.frame import L3Payload, TcpSegment

    layout = example_map()
    inspector = PacketInspector(layout)
    capture = layout.linux_hosts["desk-pc"].captures["eth0"]
    for a, b, src, dst in [(1, 2, 80, 5000), (2, 1, 5000, 80), (2, 1, 5001, 80)]:
        ip = L3Payload(IPv4Address(a), IPv4Address(b), 6, TcpSegment(src, dst))
        capture.record(PortRef("desk-pc", "eth0"), EthernetFrame("02:00:00:00:00:01", "02:00:00:00:00:02", 0x0800, ip))
    inspector.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_s, unicode="src port 80"))
    inspector.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F2))
    assert len(inspector.rows()) == 2
    inspector.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F2))
    assert len(inspector.rows()) == 1
