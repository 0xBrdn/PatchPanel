import pytest

from patchpanel.core.floors import FloorPosition
from patchpanel.core.security.camera import Camera, CameraState
from patchpanel.core.spatial.vision import VisionCone

MOUNT = FloorPosition("west", 1, 4, 3, "hall")


def test_fixed_camera_preserves_its_view_and_mount() -> None:
    camera = Camera("hall", MOUNT, -10, 70, 8)
    assert camera.position == MOUNT
    assert camera.state is CameraState.ONLINE
    assert camera.cone_at(0) == camera.cone_at(781) == VisionCone((4, 3), 350, 70, 8)


def test_sweep_reverses_at_each_end_and_wraps_clockwise() -> None:
    camera = Camera("hall", MOUNT, 350, 60, 10, sweep_arc_degrees=80, sweep_period_ticks=8)
    expected = [350, 10, 30, 10, 350, 330, 310, 330]
    assert [camera.cone_at(tick).facing_degrees for tick in range(16)] == expected * 2


@pytest.mark.parametrize("state", list(CameraState))
def test_camera_can_start_in_each_feed_state(state: CameraState) -> None:
    assert Camera("hall", MOUNT, 0, 60, 8, state=state).state is state


@pytest.mark.parametrize(("arc", "period"), [(-1, 8), (361, 8), (float("nan"), 8), (20, 0)])
def test_invalid_sweep(arc: float, period: int) -> None:
    with pytest.raises(ValueError, match="Sweep"):
        Camera("hall", MOUNT, 0, 60, 8, sweep_arc_degrees=arc, sweep_period_ticks=period)
