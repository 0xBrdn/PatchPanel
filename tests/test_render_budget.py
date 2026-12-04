from time import perf_counter

import pytest

pygame = pytest.importorskip("pygame")

from patchpanel.core.floors import FloorPosition
from patchpanel.core.npc import NPC, Role
from patchpanel.core.security.camera import Camera
from patchpanel.ui.hud import MissionStatus, draw_hud
from patchpanel.ui.render.culling import visible_cells
from patchpanel.ui.render.lighting import LightingPass
from patchpanel.ui.room_map import example_map


def test_culling_includes_partial_cells_and_respects_exclusive_edges() -> None:
    assert visible_cells(pygame.Rect(-1, 32, 33, 1), 32) == pygame.Rect(-1, 1, 2, 1)
    assert not visible_cells(pygame.Rect(3, 5, 0, 10), 32)


def test_lit_campus_frame_budget_under_dummy_driver(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    pygame.display.init()
    owns_font = not pygame.font.get_init()
    try:
        assert pygame.display.get_driver() == "dummy"
        pygame.font.init()
        screen = pygame.display.set_mode((1280, 720))
        font = pygame.font.Font(None, 22)
        layout = example_map()
        layout.rooms["office"].width = 38
        for i in range(30):
            layout.world.actors.append(NPC(id=f"npc{i}", room_id="office", position=(4 + i, 9), role=Role.EMPLOYEE))
        for i in range(12):
            layout.cameras.append(Camera(f"cam{i}", FloorPosition("main", 0, 4 + i, 7), 90, 60, 6))
        lighting = LightingPass(layout)
        lighting.debug_cones = True
        status = MissionStatus()
        frames = 60
        for i in range(frames + 1):
            if i == 1:
                start = perf_counter()
            layout.world.clock.advance()
            layout.draw(screen)
            lighting.draw(screen, (9 + i // 8, 10), 0, alarm=True)
            draw_hud(screen, font, "Office", status, i * 16, frame_ms=16)
            pygame.display.flip()
        assert (perf_counter() - start) / frames < 1 / 60
    finally:
        if owns_font:
            pygame.font.quit()
        pygame.display.quit()
