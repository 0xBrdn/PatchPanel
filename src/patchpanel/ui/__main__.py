from collections.abc import Callable

import pygame

from patchpanel.ui.interaction import draw_prompt, nearest_interaction
from patchpanel.ui.player import Player, movement_input
from patchpanel.ui.room_map import RoomMap, example_map

WINDOW_SIZE = (960, 640)
TICKS_PER_SECOND = 60
MAX_FRAME_MS = 250


def run(update: Callable[[float], None] | None = None, *, room_map: RoomMap | None = None) -> None:
    if room_map is None:
        room_map = example_map()
    player = Player.spawn(room_map)
    pygame.display.init()
    owns_font = not pygame.font.get_init()
    try:
        pygame.font.init()
        font = pygame.font.Font(None, 22)
        screen = pygame.display.set_mode(WINDOW_SIZE)
        pygame.display.set_caption("PatchPanel")
        clock = pygame.time.Clock()
        tick_credit = 0

        while True:
            elapsed_ms = clock.tick(TICKS_PER_SECOND)
            if any(event.type == pygame.QUIT for event in pygame.event.get()):
                return

            direction = movement_input()
            tick_credit += min(elapsed_ms, MAX_FRAME_MS) * TICKS_PER_SECOND
            while tick_credit >= 1000:
                if player is not None:
                    player.move(direction, 1 / TICKS_PER_SECOND, room_map)
                if update is not None:
                    update(1 / TICKS_PER_SECOND)
                tick_credit -= 1000

            room_map.draw(screen)
            if player is not None:
                player.draw(screen)
                interaction = nearest_interaction(room_map, player.position)
                if interaction is not None:
                    draw_prompt(screen, font, interaction)
            pygame.display.flip()
    finally:
        if owns_font:
            pygame.font.quit()
        pygame.display.quit()


if __name__ == "__main__":
    run()
