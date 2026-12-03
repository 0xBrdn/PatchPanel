from patchpanel.core.actor import Actor, Badge
from patchpanel.core.clock import SimClock
from patchpanel.core.events import ElevatorCalled, Event, EventBus, FloorChanged, StairsUsed
from patchpanel.core.floors import Building, Campus, Elevator, Floor, FloorPosition, Stairs
from patchpanel.core.world import Door

BUILDING = Building("west", (Floor(0, ("hall", "office")), Floor(1, ("lab",))))
HALL = FloorPosition("west", 0, 3, 5, "hall")
LAB = FloorPosition("west", 1, 2, 1)


def test_stairs_validate_room_and_badge_before_starting_trip() -> None:
    clock, events = SimClock(), EventBus()
    seen: list[Event] = []
    events.subscribe(seen.append)
    door = Door("gate", "hall", "lab", locked=True, required_badge_level=2)
    stairs = Stairs("staff", HALL, LAB, 1, door=door)
    campus = Campus((BUILDING,), (stairs,))
    actor = Actor("player", "hall", (3, 5))
    assert not campus.use_stairs(actor, stairs, clock, events)
    actor.inventory.append(Badge("staff", 2))
    actor.room_id = "office"
    assert not campus.use_stairs(actor, stairs, clock, events)
    actor.room_id = "hall"
    assert campus.use_stairs(actor, stairs, clock, events)
    assert not campus.use_stairs(actor, stairs, clock, events)
    assert not actor.move_through(door, (9, 9), events)
    assert actor.room_id == "hall"
    assert seen == [StairsUsed("player", "staff", 0, 1, True)]
    clock.advance()
    assert (actor.room_id, actor.position, actor.in_transit) == ("lab", (2, 1), False)
    assert seen[1:] == [FloorChanged("player", "west", 0, 1)]


def test_elevator_requires_open_car_and_authorized_destination() -> None:
    clock, events = SimClock(), EventBus()
    seen: list[Event] = []
    events.subscribe(seen.append)
    car = Elevator("lift", (HALL, LAB), clock, ticks_per_floor=1, door_ticks=1, badge_levels={1: 2})
    campus = Campus((BUILDING,), elevators=(car,))
    actor = Actor("player", "hall", (3, 5))
    assert not campus.ride_elevator(actor, car, 1, events)
    assert campus.call_elevator(actor, car, events)
    assert not campus.ride_elevator(actor, car, 1, events)
    actor.inventory.append(Badge("staff", 2))
    assert campus.ride_elevator(actor, car, 1, events)
    car.set_maintenance(True)
    assert not actor.in_transit
    assert actor.room_id == "hall"
    clock.advance()
    assert not campus.call_elevator(actor, car, events)
    car.set_maintenance(False)
    assert campus.call_elevator(actor, car, events)
    assert campus.ride_elevator(actor, car, 1, events)
    clock.advance()
    assert actor.room_id == "hall"
    clock.advance()
    assert (actor.room_id, actor.position, actor.in_transit) == ("lab", (2, 1), False)
    assert seen == [ElevatorCalled("player", "lift", 0), ElevatorCalled("player", "lift", 0),
                    FloorChanged("player", "west", 0, 1)]
