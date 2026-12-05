import pygame

from patchpanel.core.security.camera import CameraState, CameraStateChanged
from patchpanel.ui.cctv import CctvWall
from patchpanel.ui.room_map import example_map


def press(wall: CctvWall, key: int) -> None:
    wall.handle(pygame.event.Event(pygame.KEYDOWN, key=key))


def test_blue_switches_and_focuses_without_looping() -> None:
    layout = example_map()
    wall = CctvWall(layout, "Blue")
    press(wall, pygame.K_LEFT)
    press(wall, pygame.K_RETURN)
    press(wall, pygame.K_l)
    assert wall.selected == 1 and wall.focused
    assert layout.cameras[1].state == CameraState.ONLINE


def test_red_loops_only_selected_online_feed() -> None:
    layout = example_map()
    changes: list[CameraStateChanged] = []
    layout.world.cabling.events.subscribe(CameraStateChanged, changes.append)
    wall = CctvWall(layout, "Red")
    press(wall, pygame.K_RIGHT)
    press(wall, pygame.K_l)
    press(wall, pygame.K_l)
    assert [camera.state for camera in layout.cameras] == [CameraState.ONLINE, CameraState.LOOPED]
    assert len(changes) == 1
