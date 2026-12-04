import pytest

pygame = pytest.importorskip("pygame")

from patchpanel.core.topology import World
from patchpanel.core.world import Door, Room
from patchpanel.ui.render.lighting import LightingPass
from patchpanel.ui.room_map import TILE, RoomMap


def test_vision_mask_tracks_facing_and_live_door_and_rack_occlusion() -> None:
    world = World(rooms=[Room("a", "Hall"), Room("b", "Lab")], doors=[Door("door", "a", "b")])
    layout = RoomMap(world, {"a": pygame.Rect(1, 1, 5, 5), "b": pygame.Rect(5, 1, 5, 5)},
                     {"door": (5, 3)}, {}, {})
    lighting = LightingPass(layout)
    screen = pygame.Surface((10 * TILE, 6 * TILE))

    def brightness(x: int, facing: float = 0) -> int:
        screen.fill("white")
        lighting.draw(screen, (3, 3), facing)
        return screen.get_at((x * TILE + TILE // 2, 3 * TILE + TILE // 2)).r

    assert brightness(4) == 255
    assert brightness(2) < brightness(2, 180)
    assert brightness(6) < 255
    layout.open_doors.add("door")
    assert brightness(6) == 255
    layout.racks["rack"] = (4, 3)
    assert brightness(6) < 255
    assert brightness(3) == 255
