from collections.abc import Callable

import pygame

from patchpanel.ui.room_map import RoomMap, example_map

WINDOW_SIZE = (960, 640)
TICKS_PER_SECOND = 60
MAX_FRAME_MS = 250


def run(update: Callable[[float], None] | None = None, *, room_map: RoomMap | None = None) -> None:
    if room_map is None:
        room_map = example_map()
    pygame.display.init()
    try:
        screen = pygame.display.set_mode(WINDOW_SIZE)
        pygame.display.set_caption("PatchPanel")
        clock = pygame.time.Clock()
        tick_credit = 0

        while True:
            elapsed_ms = clock.tick(TICKS_PER_SECOND)
            if any(event.type == pygame.QUIT for event in pygame.event.get()):
                return

            tick_credit += min(elapsed_ms, MAX_FRAME_MS) * TICKS_PER_SECOND
            while tick_credit >= 1000:
                if update is not None:
                    update(1 / TICKS_PER_SECOND)
                tick_credit -= 1000

            room_map.draw(screen)
            pygame.display.flip()
    finally:
        pygame.display.quit()


if __name__ == "__main__":
    run()
