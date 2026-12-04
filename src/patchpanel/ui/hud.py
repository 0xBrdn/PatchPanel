from dataclasses import dataclass
from typing import Literal

import pygame

from patchpanel.core.mission_monitor import MissionMonitor, Outcome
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
             status: MissionStatus, elapsed_ms: int, monitor: MissionMonitor | None = None,
             *, frame_ms: float | None = None) -> None:
    minutes, seconds = divmod(elapsed_ms // 1000, 60)
    timer = f"Mission: {minutes:02}:{seconds:02}"
    if monitor is not None:
        minutes, seconds = divmod((monitor.remaining_ms + 999) // 1000, 60)
        timer = f"Left: {minutes:02}:{seconds:02}" if monitor.outcome == Outcome.RUNNING else monitor.outcome.value
    fields = (
        (f"Room: {room_name}", TEXT),
        (f"Role: {status.role}", ACCENT if status.role == "Blue" else ERROR),
        (timer, TEXT),
        (f"Alerts: {status.active_alerts}", WARNING if status.active_alerts else TEXT),
    )
    if frame_ms is not None:
        fields += ((f"Frame: {frame_ms:.1f} ms", TEXT),)
    if monitor is not None and monitor.role == "Red":
        fields += ((f"Noise: {monitor.noise}/{monitor.detection_limit}", WARNING),)
    width = screen.get_width()
    height = font.get_height() + 16
    screen.fill(SURFACE, (0, 0, width, height))
    units = len(fields) + 1
    edges = [0, *(width * i // units for i in range(2, units + 1))]
    for (label, color), left, right in zip(fields, edges, edges[1:]):
        text = font.render(label, True, color)
        screen.blit(text, (left + 8, 8), (0, 0, max(0, right - left - 16), text.get_height()))
