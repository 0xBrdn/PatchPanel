import pygame

from patchpanel.ad.auth import AuthenticationService
from patchpanel.ad.domain import Domain
from patchpanel.ui.linux_console import host_state
from patchpanel.ui.render.lighting import LightingPass
from patchpanel.ui.render.tilemap import TILE
from patchpanel.ui.render.workstation import ScreenState
from patchpanel.ui.room_map import example_map


def test_screen_follows_local_console_and_directory_session() -> None:
    layout = example_map()
    host_id = "desk-pc"
    assert layout.workstation_screen(host_id) == ScreenState.LOGIN
    host = host_state(layout, host_id)
    assert layout.workstation_screen(host_id) == ScreenState.DESKTOP
    layout.terminal_host = host_id
    assert layout.workstation_screen(host_id) == ScreenState.TERMINAL

    now = 0.0
    domain = Domain("office")
    account = domain.add_user(host.user, "fixture")
    host.directory = AuthenticationService(domain, ticket_lifetime=10, clock=lambda: now)
    assert layout.workstation_screen(host_id) == ScreenState.LOGIN
    host.directory_ticket = host.directory.authenticate(host.user, "fixture")
    assert layout.workstation_screen(host_id) == ScreenState.TERMINAL
    now = 10.0
    assert layout.workstation_screen(host_id) == ScreenState.LOGIN
    account.locked = True
    assert layout.workstation_screen(host_id) == ScreenState.LOCKED


def test_monitor_power_controls_screen_and_glow() -> None:
    layout = example_map()
    device = next(d for d in layout.world.devices if d.kind == "workstation")
    x, y = layout.host_tiles[device.id]
    center = (x * TILE + TILE // 2, y * TILE + TILE // 2)
    surface = pygame.Surface(((x + 2) * TILE, (y + 2) * TILE))
    lighting = LightingPass(layout)
    device.screen_locked = True
    assert layout.workstation_screen(device.id) == ScreenState.LOCKED
    lighting._draw_glows(surface, False)
    assert surface.get_at(center).b > 0
    device.monitor_on = False
    assert layout.workstation_screen(device.id) == ScreenState.OFF
    surface.fill("black")
    lighting._draw_glows(surface, False)
    assert surface.get_at(center) == pygame.Color("black")
