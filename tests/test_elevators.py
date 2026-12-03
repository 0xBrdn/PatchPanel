import pytest

from patchpanel.core.clock import SimClock
from patchpanel.core.floors import Building, Campus, Elevator, ElevatorState, Floor, FloorPosition


@pytest.fixture
def clock() -> SimClock:
    return SimClock()


@pytest.fixture
def car(clock: SimClock) -> Elevator:
    landings = tuple(FloorPosition("west", floor, 2, 1) for floor in (-1, 0, 2))
    return Elevator("lift", landings, clock, ticks_per_floor=2, door_ticks=2, badge_levels={2: 3})


def test_queue_respects_travel_distance_door_dwell_and_call_order(car: Elevator, clock: SimClock) -> None:
    assert not car.select_floor(2)
    assert not car.select_floor(2, badge_level=2)
    assert car.select_floor(2, badge_level=3)
    assert car.call(2)
    assert car.call(0)
    assert car.call(-1)
    for _ in range(5):
        clock.advance()
        assert car.state is ElevatorState.MOVING
    clock.advance()
    assert (car.current_floor, car.state) == (2, ElevatorState.DOORS_OPEN)
    assert car.call(2)
    clock.advance()
    assert car.state is ElevatorState.DOORS_OPEN
    clock.advance()
    assert car.state is ElevatorState.MOVING
    for _ in range(4):
        clock.advance()
    assert (car.current_floor, car.state) == (0, ElevatorState.DOORS_OPEN)
    for _ in range(4):
        clock.advance()
    assert (car.current_floor, car.state) == (-1, ElevatorState.DOORS_OPEN)
    clock.advance()
    clock.advance()
    assert car.state is ElevatorState.IDLE


def test_maintenance_finishes_active_trip_and_discards_waiting_calls(car: Elevator, clock: SimClock) -> None:
    assert car.call(0)
    assert car.call(2)
    car.set_maintenance(True)
    assert not car.call(-1)
    assert not car.select_floor(2, badge_level=3)
    for _ in range(4):
        clock.advance()
    assert (car.current_floor, car.state) == (0, ElevatorState.MAINTENANCE)
    car.set_maintenance(False)
    assert car.state is ElevatorState.IDLE
    assert not car.call(99)
    assert car.call(0)
    assert car.state is ElevatorState.DOORS_OPEN
    clock.advance()
    clock.advance()
    assert car.state is ElevatorState.IDLE


def test_campus_checks_served_floors(car: Elevator) -> None:
    building = Building("west", tuple(Floor(n, ()) for n in (-1, 0, 2)))
    assert Campus((building,), elevators=(car,)).elevators == (car,)
    with pytest.raises(ValueError, match="Unknown floor"):
        Campus((), elevators=(car,))
    with pytest.raises(ValueError, match="Duplicate elevator ID"):
        Campus((building,), elevators=(car, car))
