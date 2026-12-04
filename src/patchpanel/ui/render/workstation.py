from enum import StrEnum

import pygame

from patchpanel.cli.linux.state import ShellState
from patchpanel.core.world import PhysicalDevice
from patchpanel.ui.theme import ACCENT, TEXT


class ScreenState(StrEnum):
    OFF = "off"
    LOCKED = "locked"
    LOGIN = "login"
    DESKTOP = "desktop"
    TERMINAL = "terminal"


GLOW = {
    ScreenState.LOCKED: (8, 11, 23),
    ScreenState.LOGIN: (4, 23, 36),
    ScreenState.DESKTOP: (12, 35, 44),
    ScreenState.TERMINAL: (4, 26, 13),
}


def screen_state(device: PhysicalDevice, host: ShellState | None, terminal_open: bool) -> ScreenState:
    if not device.monitor_on:
        return ScreenState.OFF
    if device.screen_locked:
        return ScreenState.LOCKED
    if host is None:
        return ScreenState.LOGIN
    if host.directory is not None:
        account = host.directory.domain.users.get(host.user.casefold())
        if account and account.locked:
            return ScreenState.LOCKED
        if not host.has_directory_session:
            return ScreenState.LOGIN
    return ScreenState.TERMINAL if terminal_open else ScreenState.DESKTOP


def draw_screen(surface: pygame.Surface, rect: pygame.Rect, state: ScreenState) -> None:
    if state == ScreenState.OFF:
        return
    surface.fill(GLOW[state], rect)
    x, y = rect.center
    if state == ScreenState.LOCKED:
        pygame.draw.rect(surface, TEXT, (x - 2, y - 4, 5, 6), 1, 2)
        surface.fill(ACCENT, (x - 4, y, 9, 5))
    elif state == ScreenState.LOGIN:
        pygame.draw.circle(surface, TEXT, (x, y - 3), 2)
        surface.fill(TEXT, (x - 4, y + 1, 9, 3))
    elif state == ScreenState.DESKTOP:
        pygame.draw.rect(surface, TEXT, rect.inflate(-7, -5), 1)
        surface.fill(ACCENT, (rect.left, rect.bottom - 2, rect.width, 2))
    else:
        pygame.draw.lines(surface, ACCENT, False, [(x - 6, y - 3), (x - 3, y), (x - 6, y + 3)])
        surface.fill(TEXT, (x - 1, y + 3, 5, 1))
