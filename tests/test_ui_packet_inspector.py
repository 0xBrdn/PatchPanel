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
