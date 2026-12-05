from dataclasses import dataclass

import pygame

from patchpanel.core.settings import Keybinds
from patchpanel.ui.room_map import TILE, RoomMap
from patchpanel.ui.theme import ACCENT, BACKGROUND, TEXT


@dataclass(frozen=True)
class Interaction:
    target_id: str
    label: str
    center: tuple[int, int]
    console: str | None = None


def nearest_interaction(layout: RoomMap, position: pygame.Vector2, bindings: Keybinds | None = None) -> Interaction | None:
    bindings = bindings or Keybinds()
    tile = (int(position.x // TILE), int(position.y // TILE))
    rooms = {key for key, bounds in layout.rooms.items() if bounds.collidepoint(tile)}
    candidates = []
    for door in layout.world.doors:
        if rooms.intersection((door.room_a_id, door.room_b_id)) and door.id not in layout.open_doors:
            label = f"[{bindings.door.upper()}] Scan Badge" if door.controller is not None else f"[{bindings.door.upper()}] Open Door"
            result = layout.reader_result(door.id)
            if result is not None:
                label = "Access granted" if result else f"[{bindings.door.upper()}] Retry Badge"
            candidates.append((door.id, label, layout.doors[door.id], None))
    for room, (x, y) in layout.whiteboards.items():
        if room in rooms:
            for column in (x, x + 1):
                candidates.append((room, f"[{bindings.interact.upper()}] View Network Whiteboard", (column, y), "whiteboard"))
    for room, fixtures in layout.break_fixtures.items():
        if room not in rooms:
            continue
        for kind, location in fixtures.items():
            coffee = kind == "coffee_machine"
            if layout.dispensing(room, kind):
                label = "Coffee ready" if coffee else "Snack dispensed"
            else:
                label = f"[{bindings.interact.upper()}] Pour Coffee" if coffee else f"[{bindings.interact.upper()}] Get Snack"
            candidates.append((room, label, location, kind))
    for jack in layout.world.wall_jacks:
        if jack.room_id in rooms:
            candidates.append((jack.id, f"[{bindings.plug_cable.upper()}] Plug Cable", layout.jacks[jack.id], None))
    for device in layout.world.devices:
        if device.kind in ("switch", "router") and device.room_id in rooms and device.rack_id in layout.racks:
            candidates.append((device.id, f"[{bindings.interact.upper()}] Open {device.kind.title()} Console", layout.racks[device.rack_id], "ios"))

        elif device.kind in ("server", "workstation", "laptop") and device.room_id in rooms:
            location = layout.host_tiles.get(device.id, layout.racks.get(device.rack_id))
            if location is not None:
                candidates.append((device.id, f"[{bindings.interact.upper()}] Open Linux Shell", location, "linux"))

    nearest = None
    limit = (1.5 * TILE) ** 2
    for target_id, label, (x, y), console in candidates:
        center = (x * TILE + TILE // 2, y * TILE + TILE // 2)
        distance = position.distance_squared_to(center)
        if distance <= limit and (nearest is None or distance < limit):
            nearest = Interaction(target_id, label, center, console)
            limit = distance
    return nearest


def draw_prompt(screen: pygame.Surface, font: pygame.font.Font, interaction: Interaction) -> None:
    text = font.render(interaction.label, True, TEXT)
    box = text.get_rect().inflate(14, 8)
    x, y = interaction.center
    box.midbottom = (x, y - TILE // 2 - 3)
    box.clamp_ip(screen.get_rect())
    pygame.draw.rect(screen, BACKGROUND, box, border_radius=4)
    pygame.draw.rect(screen, ACCENT, box, 1, border_radius=4)
    screen.blit(text, text.get_rect(center=box.center))
