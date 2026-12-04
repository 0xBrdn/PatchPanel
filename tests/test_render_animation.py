import pytest

from patchpanel.ui.render.animation import Animation, Frame


def test_loop_emits_each_frame_event_across_boundaries_and_skipped_frames() -> None:
    events: list[str] = []
    frames = [Frame("left", 60, "step"), Frame("idle", 20), Frame("right", 40, "step")]
    animation = Animation(frames, on_event=events.append)
    animation.advance(60)
    assert animation.frame == frames[1]
    assert events == ["step"]
    animation.advance(180)
    assert animation.frame == frames[0]
    assert events == ["step"] * 5
    assert not animation.finished


def test_once_holds_the_final_sprite_after_its_full_duration() -> None:
    events: list[str] = []
    animation = Animation([Frame("start", 5), Frame("end", 10, "land")], loop=False, on_event=events.append)
    animation.advance(14)
    assert animation.frame.sprite_id == "end" and not animation.finished
    animation.advance(1)
    animation.advance(1000)
    assert animation.finished and animation.frame.sprite_id == "end"
    assert events == ["land"]


def test_silent_loop_preserves_partial_frame_time_across_many_cycles() -> None:
    animation = Animation([Frame("a", 3), Frame("b", 7)])
    animation.advance(2)
    animation.advance(10**12 + 1)
    assert animation.frame.sprite_id == "b"
    animation.advance(7)
    assert animation.frame.sprite_id == "a"


def test_invalid_sequences_and_durations_are_rejected() -> None:
    with pytest.raises(ValueError):
        Animation([])
    with pytest.raises(ValueError):
        Frame("idle", 0)
    with pytest.raises(ValueError):
        Animation([Frame("idle", 1)]).advance(-1)
