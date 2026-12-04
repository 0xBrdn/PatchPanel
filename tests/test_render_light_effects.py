import pytest

pygame = pytest.importorskip("pygame")

from patchpanel.core.floors import FloorPosition
from patchpanel.core.npc import NPC, Role
from patchpanel.core.security.camera import Camera, CameraState
from patchpanel.core.topology import World
from patchpanel.core.world import PhysicalDevice, Room
from patchpanel.ui.render.lighting import LightingPass
from patchpanel.ui.room_map import TILE, RoomMap


def test_monitor_alarm_and_debug_cones_use_live_state() -> None:
    npc = NPC(id="lee", room_id="lab", position=(5, 2), role=Role.EMPLOYEE)
    world = World([Room("lab", "Lab")], actors=[npc], devices=[PhysicalDevice("pc", "workstation", "lab")])
    camera = Camera("cam", FloorPosition("main", 0, 2, 4), 0, 60, 3)
    layout = RoomMap(world, {"lab": pygame.Rect(0, 0, 10, 7)}, {}, {}, {},
                     host_tiles={"pc": (2, 2)}, cameras=[camera])
    lighting = LightingPass(layout)
    screen = pygame.Surface((10 * TILE, 7 * TILE))

    def pixel(x: int, y: int, *, alarm: bool = False) -> pygame.Color:
        screen.fill((20, 20, 20))
        lighting.draw(screen, (1, 2), 0, alarm=alarm)
        return screen.get_at((x * TILE + TILE // 2, y * TILE + TILE // 2))

    monitor = pixel(2, 2)
    assert monitor.b > monitor.r
    assert pixel(2, 2, alarm=True).r > monitor.r
    camera_off, npc_off = pixel(3, 4), pixel(6, 2)
    lighting.debug_cones = True
    assert pixel(3, 4).b > camera_off.b
    assert pixel(6, 2).r > npc_off.r
    camera.state = CameraState.OFFLINE
    assert pixel(3, 4) == camera_off


def test_shadow_boundary_has_intermediate_brightness() -> None:
    world = World([Room("lab", "Lab")])
    layout = RoomMap(world, {"lab": pygame.Rect(0, 0, 8, 5)}, {}, {}, {})
    lighting = LightingPass(layout)
    screen = pygame.Surface((8 * TILE, 5 * TILE))
    screen.fill("white")
    lighting.draw(screen, (3, 2), 0)
    row = 2 * TILE + TILE // 2
    ramp = [screen.get_at((x, row)).r for x in range(2 * TILE + TILE // 2, 3 * TILE + TILE // 2)]
    assert ramp == sorted(ramp)
    assert len(set(ramp)) > 2
