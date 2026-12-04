import pygame
import pytest

from patchpanel.core.cabling import EthernetCable, PortRef
from patchpanel.core.events import BadgeScanned
from patchpanel.ui.interaction import nearest_interaction
from patchpanel.ui.room_map import TILE, example_map
from patchpanel.ui.theme import ACCENT, ERROR, WARNING


def test_cable_draws_only_while_both_ends_are_connected() -> None:
    layout = example_map()
    screen = pygame.Surface((30 * TILE, 18 * TILE))
    cable = EthernetCable("patch")
    cabling = layout.world.cabling
    jack = PortRef("jack")
    host = PortRef("desk-pc", "eth0")
    x, y = layout.jacks[jack.owner_id]
    u, v = layout.host_tiles[host.owner_id]
    middle = ((x + u + 1) * TILE // 2, (y + v + 1) * TILE // 2 + 5)
    cabling.plug(cable, jack)
    layout.draw(screen)
    floor = screen.get_at(middle)
    cabling.plug(cable, host)
    layout.draw(screen)
    assert screen.get_at(middle) == ACCENT
    cabling.unplug(cable, jack)
    layout.draw(screen)
    assert screen.get_at(middle) == floor


@pytest.mark.parametrize(("kind", "prompt", "response"), [
    ("coffee_machine", "[E] Pour Coffee", "Coffee ready"),
    ("vending_machine", "[E] Get Snack", "Snack dispensed"),
])
def test_machine_prompt_returns_after_dispensing(kind: str, prompt: str, response: str) -> None:
    layout = example_map()
    tile = layout.break_fixtures["office"][kind]
    position = (pygame.Vector2(tile) + (0.5, 0.5)) * TILE
    target = nearest_interaction(layout, position)
    assert target is not None and target.label == prompt and target.console == kind
    layout.dispense(target.target_id, kind)
    assert nearest_interaction(layout, position).label == response
    for _ in range(120):
        layout.world.clock.advance()
    assert nearest_interaction(layout, position).label == prompt


def test_reader_displays_scan_result_then_returns_to_idle() -> None:
    layout = example_map()
    door = layout.world.doors[0]
    x, y = layout.doors[door.id]
    led = ((x + 1) * TILE - 7, y * TILE + 4)
    screen = pygame.Surface((30 * TILE, 18 * TILE))
    for granted, color in [(False, ERROR), (True, ACCENT)]:
        layout.world.cabling.events.publish(BadgeScanned(door.id, None, None, "office", 0, granted, "test"))
        layout.draw(screen)
        assert screen.get_at(led) == color
    for _ in range(120):
        layout.world.clock.advance()
    layout.draw(screen)
    assert screen.get_at(led) == WARNING
