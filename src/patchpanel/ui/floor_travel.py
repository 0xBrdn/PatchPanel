from dataclasses import dataclass

from patchpanel.core.actor import Actor
from patchpanel.core.floors import Elevator, ElevatorState, Stairs
from patchpanel.core.topology import World


@dataclass(frozen=True)
class TravelOption:
    fixture: Elevator | Stairs
    origin: int
    destination: int

    @property
    def label(self) -> str:
        if isinstance(self.fixture, Stairs):
            return f"[T] Take stairs to floor {self.destination}"
        if self.fixture.state == ElevatorState.MAINTENANCE:
            return "Elevator out of service"
        if self.fixture.state == ElevatorState.DOORS_OPEN and self.fixture.current_floor == self.origin:
            return f"[T] Ride to floor {self.destination}"
        return f"[T] Call elevator for floor {self.destination}"

    def use(self, world: World, actor: Actor) -> bool:
        campus = world.campus
        assert campus is not None
        events = world.cabling.events
        if isinstance(self.fixture, Stairs):
            return campus.use_stairs(actor, self.fixture, world.clock, events)
        if self.fixture.state == ElevatorState.DOORS_OPEN and self.fixture.current_floor == self.origin:
            return campus.ride_elevator(actor, self.fixture, self.destination, events)
        return campus.call_elevator(actor, self.fixture, events)


def travel_options(world: World, room: str | None, tile: tuple[int, int]) -> list[TravelOption]:
    campus = world.campus
    if campus is None or room is None:
        return []
    options = []
    for fixture in (*campus.stairs, *campus.elevators):
        landings = (fixture.start, fixture.end) if isinstance(fixture, Stairs) else fixture.landings
        for origin in landings:
            if tile == (origin.x, origin.y) and room == campus.landing_room(origin):
                options.extend(TravelOption(fixture, origin.floor_number, end.floor_number)
                               for end in landings if end != origin and campus.landing_room(end) is not None)
    return options
