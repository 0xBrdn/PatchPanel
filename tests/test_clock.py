import pytest

from patchpanel.core.clock import SimClock


def test_callbacks_follow_tick_then_registration_order() -> None:
    clock = SimClock(tick_seconds=0.25)
    calls: list[tuple[str, int, float]] = []

    def record(label: str) -> None:
        calls.append((label, clock.tick, clock.sim_time))

    def first() -> None:
        record("first")
        clock.schedule(1, lambda: record("nested"))

    clock.schedule(2, lambda: record("second"))
    clock.schedule(1, first)
    assert (clock.tick, clock.sim_time) == (0, 0.0)
    clock.advance()
    assert calls == [("first", 1, 0.25)]
    clock.advance()
    clock.advance()
    assert calls == [("first", 1, 0.25), ("second", 2, 0.5), ("nested", 2, 0.5)]
    assert clock.sim_time == 0.75


@pytest.mark.parametrize("duration", [0.0, -0.5, float("inf"), float("nan")])
def test_tick_duration_must_be_finite_and_positive(duration: float) -> None:
    with pytest.raises(ValueError):
        SimClock(duration)


@pytest.mark.parametrize("delay", [-1, 0])
def test_schedule_requires_a_future_tick(delay: int) -> None:
    with pytest.raises(ValueError):
        SimClock().schedule(delay, lambda: None)
