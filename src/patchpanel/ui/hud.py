from dataclasses import dataclass
from typing import Literal

import pygame

from patchpanel.ui.room_map import TILE, RoomMap
from patchpanel.ui.theme import ACCENT, ERROR, SURFACE, TEXT, WARNING


@dataclass
class MissionStatus:
    role: Literal["Blue", "Red"] = "Blue"
    active_alerts: int = 0


def current_room(layout: RoomMap, position: pygame.Vector2, previous: str | None) -> str | None:
    tile = (int(position.x // TILE), int(position.y // TILE))
    if previous in layout.rooms and layout.rooms[previous].collidepoint(tile):
        return previous
    return next((room.id for room in layout.world.rooms if layout.rooms[room.id].collidepoint(tile)), None)


def draw_hud(screen: pygame.Surface, font: pygame.font.Font, room_name: str,
             status: MissionStatus, elapsed_ms: int) -> None:
    minutes, seconds = divmod(elapsed_ms // 1000, 60)
    fields = (
        (f"Room: {room_name}", TEXT),
        (f"Role: {status.role}", ACCENT if status.role == "Blue" else ERROR),
        (f"Mission: {minutes:02}:{seconds:02}", TEXT),
        (f"Alerts: {status.active_alerts}", WARNING if status.active_alerts else TEXT),
    )
    width = screen.get_width()
    height = font.get_height() + 16
    screen.fill(SURFACE, (0, 0, width, height))
    edges = (0, width * 2 // 5, width * 3 // 5, width * 4 // 5, width)
    for (label, color), left, right in zip(fields, edges, edges[1:]):
        text = font.render(label, True, color)
        screen.blit(text, (left + 8, 8), (0, 0, max(0, right - left - 16), text.get_height()))
