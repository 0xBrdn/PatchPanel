import pytest

from patchpanel.core.replay import Action, ReplayInput, replay

LOG = (ReplayInput(1, Action.SCAN_BADGE), ReplayInput(1, Action.INSERT_USB), ReplayInput(3, Action.INSERT_USB))


def test_seed_and_input_log_reproduce_the_complete_trace() -> None:
    result = replay(42, LOG, ticks=20)
    other = replay(17, LOG, ticks=20)
    assert result == replay(42, LOG, ticks=20)
    assert [f.position for f in other.frames] != [f.position for f in result.frames]
    assert [f.suspicion for f in result.frames[:3]] == [40, 40, 80]
    assert [f.detection_level for f in result.frames[:5]] == [0, 0, 0, 0, 1]
    assert [a.observed_tick for a in result.alerts] == [3]
    assert [d.rule_id for d in result.detections] == ["badge-denied", "usb-insertion", "usb-insertion"]
    incident, = result.incidents
    assert incident.entity == "office" and incident.timeline == result.detections


def test_same_tick_input_order_and_idle_ticks_are_preserved() -> None:
    result = replay(42, (LOG[1], LOG[0]), ticks=6)
    assert [r.kind for r in result.records] == ["usb_inserted", "scan"]
    assert result.records[0].timestamp == result.records[1].timestamp == 1 / 60
    assert len(result.frames) == 6 and not result.alerts
    assert not replay(42, (), ticks=0).frames


@pytest.mark.parametrize("timestamps", [(0,), (4,), (2, 1)])
def test_invalid_input_timing_is_rejected(timestamps: tuple[int, ...]) -> None:
    with pytest.raises(ValueError, match="Input ticks"):
        replay(0, tuple(ReplayInput(t, Action.SCAN_BADGE) for t in timestamps), ticks=3)
