import pygame

from patchpanel.core.events import PortRef
from patchpanel.core.settings import Keybinds, Settings
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.core.events import EventBus
from patchpanel.ui.__main__ import caption_text
from patchpanel.ui.interaction import nearest_interaction
from patchpanel.ui.preferences import Preferences
from patchpanel.ui.render.device_leds import DeviceLeds, LedState
from patchpanel.ui.room_map import TILE, example_map
from patchpanel.ui.theme import status_colors


def test_reduced_flashing_keeps_a_busy_port_lit() -> None:
    device = PhysicalDevice("sw", "switch", "office", interfaces=[NetworkInterface("p", 100, link_up=True)])
    leds = DeviceLeds([device], EventBus())
    port = PortRef("sw", "p")
    leds.sample(0, lambda _: 0)
    leds.sample(1, lambda _: 8)
    assert leds.state(port, 1) == LedState.ACTIVITY
    assert leds.state(port, 1, show_activity=False) == LedState.LINK


def test_color_blind_mode_refreshes_cached_floor_tiles() -> None:
    layout = example_map()
    screen = pygame.Surface((640, 480))
    layout._draw_floor(screen)
    original = screen.copy()
    layout.accessibility.color_blind_palette = True
    layout._draw_floor(screen)
    point = (7 * TILE, 9 * TILE)
    assert screen.get_at(point) != original.get_at(point)
    assert status_colors(True)[0] == (86, 180, 233)
    layout.accessibility.color_blind_palette = False
    layout._draw_floor(screen)
    assert screen.get_at(point) == original.get_at(point)


def test_audio_captions_identify_security_alerts_and_footsteps() -> None:
    assert caption_text("step_tile") == caption_text("step_carpet") == "Footsteps nearby"
    assert caption_text("alarm_security") == "Security alarm"
    assert caption_text("badge_beep_ok") != caption_text("badge_beep_denied")


def test_reassigned_key_is_available_for_another_game_action() -> None:
    preferences = Preferences(Settings())
    preferences.tab = 1
    bindings = preferences.draft.keybinds
    for field, key in (("gadgets", pygame.K_j), ("door", pygame.K_g)):
        preferences.row = bindings.__struct_fields__.index(field)
        preferences.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
        preferences.handle(pygame.event.Event(pygame.KEYDOWN, key=key))
    assert bindings.gadgets == "j" and bindings.door == "g"
    layout = example_map()
    pos = (pygame.Vector2(layout.doors["closet-door"]) + (0.5, 0.5)) * TILE
    assert nearest_interaction(layout, pos, bindings).label == "[G] Open Door"
    assert nearest_interaction(layout, pos, Keybinds()).label == "[F] Open Door"
