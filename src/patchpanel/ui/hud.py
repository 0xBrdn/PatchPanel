from dataclasses import dataclass
from typing import Literal

import pygame

from patchpanel.core.detection.level import DetectionTier
from patchpanel.core.detection.suspicion import SuspicionTier
from patchpanel.core.npc import NPC
from patchpanel.core.mission_monitor import MissionMonitor, Outcome
from patchpanel.ui.room_map import TILE, RoomMap
from patchpanel.ui.theme import BACKGROUND, SURFACE, TEXT, status_colors


@dataclass
class MissionStatus:
    role: Literal["Blue", "Red"] = "Blue"
    active_alerts: int = 0


def current_room(layout: RoomMap, position: pygame.Vector2, previous: str | None) -> str | None:
    tile = (int(position.x // TILE), int(position.y // TILE))
    if previous in layout.rooms and layout.rooms[previous].collidepoint(tile):
        return previous
    campus = layout.world.campus
    if campus is not None and previous in layout.rooms:
        for building in campus.buildings:
            for floor in building.floors:
                if previous in floor.room_ids:
                    return next((key for key in floor.room_ids if layout.rooms[key].collidepoint(tile)), None)
    return next((room.id for room in layout.world.rooms if layout.rooms[room.id].collidepoint(tile)), None)


def draw_hud(screen: pygame.Surface, font: pygame.font.Font, room_name: str,
             status: MissionStatus, elapsed_ms: int, monitor: MissionMonitor | None = None,
             *, frame_ms: float | None = None, layout: RoomMap | None = None,
             room_id: str | None = None, player_tile: tuple[int, int] | None = None) -> None:
    accent, warning, alarm = status_colors(bool(layout and layout.accessibility.color_blind_palette))
    minutes, seconds = divmod(elapsed_ms // 1000, 60)
    timer = f"Mission: {minutes:02}:{seconds:02}"
    if monitor is not None:
        minutes, seconds = divmod((monitor.remaining_ms + 999) // 1000, 60)
        timer = f"Left: {minutes:02}:{seconds:02}" if monitor.outcome == Outcome.RUNNING else monitor.outcome.value
    fields = (
        (f"Room: {room_name}", TEXT),
        (f"Role: {status.role}", accent if status.role == "Blue" else alarm),
        (timer, TEXT),
        (f"Alerts: {status.active_alerts}", warning if status.active_alerts else TEXT),
    )
    if frame_ms is not None:
        fields += ((f"Frame: {frame_ms:.1f} ms", TEXT),)
    if monitor is not None and monitor.role == "Red":
        fields += ((f"Noise: {monitor.noise}/{monitor.detection_limit}", warning),)
    width = screen.get_width()
    height = font.get_height() + 16
    screen.fill(SURFACE, (0, 0, width, height))
    units = len(fields) + 1
    edges = [0, *(width * i // units for i in range(2, units + 1))]
    for (label, color), left, right in zip(fields, edges, edges[1:]):
        text = font.render(label, True, color)
        screen.blit(text, (left + 8, 8), (0, 0, max(0, right - left - 16), text.get_height()))

    if monitor is not None:
        meter = monitor.detection
        color = {DetectionTier.NORMAL: accent, DetectionTier.ELEVATED: warning,
                 DetectionTier.LOCKDOWN: alarm}[meter.tier]
        labels = [f"Detection {meter.level}% · {meter.tier.value.title()}",
                  f"Objectives {sum(monitor.results.values())}/{len(monitor.results)}"]
        labels.extend(f"{'[x]' if done else '[ ]'} {name}" for name, done in monitor.results.items())
        line = font.get_linesize()
        panel = pygame.Rect(0, height, max(font.size(label)[0] for label in labels) + 16,
                            line * len(labels) + 18)
        screen.fill(SURFACE, panel)
        bar = pygame.Rect(8, height + line + 3, panel.width - 16, 5)
        screen.fill(BACKGROUND, bar)
        screen.fill(color, (bar.x, bar.y, bar.width * meter.level // 100, bar.height))
        for x in (bar.centerx, bar.right - 1):
            pygame.draw.line(screen, TEXT, (x, bar.top), (x, bar.bottom - 1))
        for i, label in enumerate(labels):
            text = font.render(label, True, color if i == 0 else TEXT)
            screen.blit(text, (8, height + 2 + i * line + (10 if i else 0)))
    if layout is not None and room_id is not None and player_tile is not None:
        draw_minimap(screen, font, layout, room_id, player_tile, height)


def draw_minimap(screen: pygame.Surface, font: pygame.font.Font, layout: RoomMap, room: str,
                 player: tuple[int, int], top: int) -> None:
    accent, warning, alarm = status_colors(layout.accessibility.color_blind_palette)
    campus = layout.world.campus
    assert campus is not None
    location = campus.position_in_room(room, *player)
    floor = next(f for b in campus.buildings if b.id == location.building_id
                 for f in b.floors if f.number == location.floor_number)
    rooms = [layout.rooms[key] for key in floor.room_ids]
    bounds = rooms[0].unionall(rooms[1:])
    panel = pygame.Rect(screen.get_width() - 150, top, 150, 100)
    screen.fill(SURFACE, panel)
    label = font.render(f"{location.building_id} · Floor {floor.number}", True, TEXT)
    screen.blit(label, (panel.x + 5, panel.y + 2))
    area = panel.inflate(-12, -8)
    area.top += font.get_linesize()
    area.bottom = panel.bottom - 5
    scale = min(area.width / max(1, bounds.width), area.height / max(1, bounds.height))

    def point(x: float, y: float) -> tuple[int, int]:
        return (round(area.centerx + (x - bounds.left - bounds.width / 2) * scale),
                round(area.centery + (y - bounds.top - bounds.height / 2) * scale))

    for rect in rooms:
        pygame.draw.rect(screen, TEXT, (*point(rect.x, rect.y), max(1, round(rect.width * scale)),
                                        max(1, round(rect.height * scale))), 1)
    for actor in layout.world.actors:
        if isinstance(actor, NPC) and not actor.in_transit and actor.room_id in floor.room_ids:
            tier = actor.suspicion.tier
            if tier != SuspicionTier.CALM:
                x, y = actor.position
                color = alarm if tier == SuspicionTier.ALERTED else warning
                radius = 2 if tier == SuspicionTier.CURIOUS else 3
                pygame.draw.circle(screen, color, point(x + 0.5, y + 0.5), radius)
    pygame.draw.circle(screen, accent, point(player[0] + 0.5, player[1] + 0.5), 3)
