import pytest

from patchpanel.core.clock import SimClock
from patchpanel.core.floors import Building, Campus, Floor, FloorPosition, Stairs
from patchpanel.core.world import Door

LOWER = FloorPosition("west", 0, 3, 5)
UPPER = FloorPosition("west", 1, 2, 1)


@pytest.mark.parametrize(("origin", "destination"), [(LOWER, UPPER), (UPPER, LOWER)])
def test_open_stairs_arrive_after_traversal_time(origin: FloorPosition, destination: FloorPosition) -> None:
    stairs = Stairs("west-stairs", LOWER, UPPER, traversal_ticks=2)
    clock = SimClock()
    arrivals: list[FloorPosition] = []
    assert stairs.noisy
    assert stairs.traverse(origin, clock, arrivals.append)
    clock.advance()
    assert arrivals == []
    clock.advance()
    clock.advance()
    assert arrivals == [destination]


def test_gate_checks_current_door_state_at_departure() -> None:
    door = Door("gate", "hall", "landing", locked=True, required_badge_level=2)
    stairs = Stairs("staff", LOWER, UPPER, 1, noisy=False, door=door)
    clock = SimClock()
    arrivals: list[FloorPosition] = []
    assert not stairs.noisy
    assert not stairs.traverse(LOWER, clock, arrivals.append, badge_level=1)
    assert stairs.traverse(LOWER, clock, arrivals.append, badge_level=2)
    door.locked = False
    assert stairs.traverse(UPPER, clock, arrivals.append)
    assert not stairs.traverse(FloorPosition("west", 0, 3, 4), clock, arrivals.append)
    clock.advance()
    assert arrivals == [UPPER, LOWER]


def test_campus_checks_stair_landings_and_ids() -> None:
    stairs = Stairs("west-stairs", LOWER, UPPER, 2)
    buildings = (Building("west", (Floor(0, ()), Floor(1, ()))),)
    assert Campus(buildings, (stairs,)).stairs == (stairs,)
    with pytest.raises(ValueError, match="Unknown floor"):
        Campus((Building("west", (Floor(0, ()),)),), (stairs,))
    with pytest.raises(ValueError, match="Duplicate stairs ID"):
        Campus(buildings, (stairs, stairs))


def test_stairs_require_distinct_floors_and_positive_travel_time() -> None:
    with pytest.raises(ValueError, match="different floors"):
        Stairs("flat", LOWER, LOWER, 1)
    with pytest.raises(ValueError, match="same building"):
        Stairs("bridge", LOWER, FloorPosition("east", 1, 2, 1), 1)
    with pytest.raises(ValueError, match="positive"):
        Stairs("instant", LOWER, UPPER, 0)
