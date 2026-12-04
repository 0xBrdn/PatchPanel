import pytest

from patchpanel.ui.render.camera import Camera


def test_follow_is_frame_rate_independent_and_clamps_at_zoom_limits() -> None:
    large = Camera((-20, 10, 300, 180), (100, 80))
    small = Camera(large.bounds, large.viewport)
    large.follow((1000, -1000), 0.5)
    for _ in range(5):
        small.follow((1000, -1000), 0.1)
    assert small.center == pytest.approx(large.center)
    assert 180 < large.center[0] < 230
    large.follow((1000, -1000), 10)
    assert large.center == pytest.approx((230, 50))
    large.step_zoom(-100)
    assert large.zoom == 0.5
    assert large.center == (180, 90)
    large.step_zoom(100)
    assert large.zoom == 3


def test_small_world_stays_centered_and_shake_does_not_move_follow_target() -> None:
    tiny = Camera((-10, 20, 40, 30), (100, 80), smoothing=0)
    tiny.follow((500, 300), 1)
    assert tiny.center == (10, 35)
    camera = Camera((0, 0, 1000, 800), (320, 180), smoothing=0)
    camera.step_zoom(1)
    target = (400.5, 300.25)
    camera.follow(target, 0)
    assert camera.world_to_screen(target) == (160, 90)
    camera.shake(6, 0.2)
    camera.follow(target, 0.01)
    assert camera.center != target
    point = (-10.25, 28.125)
    assert camera.screen_to_world(camera.world_to_screen(point)) == pytest.approx(point)
    camera.follow(target, 0.19)
    assert camera.center == target
