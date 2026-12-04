import pytest

pygame = pytest.importorskip("pygame")

from patchpanel.core.cabling import EthernetCable
from patchpanel.core.events import PortRef
from patchpanel.ui.interaction import nearest_interaction
from patchpanel.ui.room_map import TILE, example_map
from patchpanel.ui.whiteboard import Whiteboard


def test_archived_diagram_preserves_a_disconnected_link() -> None:
    layout = example_map()
    left = PortRef("router", "Gi0/0")
    right = PortRef("switch", "Gi0/1")
    cable = EthernetCable("uplink")
    for port in (left, right):
        layout.world.cabling.plug(cable, port)
    board = Whiteboard(layout.world)
    assert board.diagram.links == ((left, right),)
    layout.world.cabling.unplug(cable, left)
    assert board.diagram.links == ()
    board.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB))
    assert board.diagram.links == ((left, right),)
    assert board.diagram.devices == ("desk-pc", "router", "switch")
    board.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB))
    assert board.diagram.links == ()


def test_board_is_interactive_from_either_end() -> None:
    layout = example_map()
    x, y = layout.whiteboards["office"]
    for column in (x, x + 1):
        target = nearest_interaction(layout, pygame.Vector2(column + 0.5, y + 1.5) * TILE)
        assert target is not None and target.console == "whiteboard"
