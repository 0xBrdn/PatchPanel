from __future__ import annotations

from dataclasses import dataclass, field
from math import atan2, ceil, degrees, floor

import pygame

from patchpanel.core.settings import Keybinds, PlayerLook
from patchpanel.ui.room_map import TILE, RoomMap
from patchpanel.ui.theme import ACCENT, BACKGROUND, TEXT

SPEED = 150
HALF_SIZE = 8


@dataclass
class Player:
    position: pygame.Vector2
    facing_degrees: float = 0.0
    look: PlayerLook = field(default_factory=PlayerLook)

    @classmethod
    def spawn(cls, room_map: RoomMap, *, look: PlayerLook | None = None) -> Player | None:
        for room in room_map.world.rooms:
            interior = room_map.rooms[room.id].inflate(-2, -2)
            if interior.width > 0 and interior.height > 0:
                position = (pygame.Vector2(interior.center) + (0.5, 0.5)) * TILE
                return cls(position, look=look if look is not None else PlayerLook())
        return None

    def move(self, direction: pygame.Vector2, dt: float, room_map: RoomMap) -> None:
        if not direction or dt <= 0:
            return
        self.facing_degrees = degrees(atan2(direction.y, direction.x))
        delta = direction.normalize() * SPEED * dt
        steps = ceil(max(abs(delta.x), abs(delta.y)) / HALF_SIZE)
        for _ in range(steps):
            for axis in (0, 1):
                candidate = self.position.copy()
                candidate[axis] += delta[axis] / steps
                xs = (floor((candidate.x - HALF_SIZE) / TILE), ceil((candidate.x + HALF_SIZE) / TILE) - 1)
                ys = (floor((candidate.y - HALF_SIZE) / TILE), ceil((candidate.y + HALF_SIZE) / TILE) - 1)
                if all(room_map.walkable((x, y)) for x in xs for y in ys):
                    self.position = candidate

    def draw(self, screen: pygame.Surface) -> None:
        x, y = round(self.position.x), round(self.position.y)
        pygame.draw.circle(screen, BACKGROUND, (x, y), HALF_SIZE + 1)
        pygame.draw.circle(screen, ACCENT, (x, y), HALF_SIZE)
        pygame.draw.circle(screen, TEXT, (x, y - 3), 4)


def movement_input(bindings: Keybinds | None = None) -> pygame.Vector2:
    keys = pygame.key.get_pressed()
    bindings = bindings or Keybinds()

    def pressed(names: tuple[str, ...]) -> bool:
        return any(keys[pygame.key.key_code(name)] for name in names)

    right = pressed(bindings.move_right)
    left = pressed(bindings.move_left)
    down = pressed(bindings.move_down)
    up = pressed(bindings.move_up)
    return pygame.Vector2(right - left, down - up)
