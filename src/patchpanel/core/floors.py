from collections import deque
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from enum import Enum

from patchpanel.core.actor import Actor
from patchpanel.core.clock import SimClock
from patchpanel.core.events import ElevatorCalled, EventBus, FloorChanged, StairsUsed
from patchpanel.core.perimeter import Fence, OutdoorZone
from patchpanel.core.spatial.grid import TileGrid
from patchpanel.core.world import Door


@dataclass(frozen=True)
class FloorPosition:
    building_id: str
    floor_number: int
    x: int
    y: int
    room_id: str | None = None


@dataclass(frozen=True)
class Stairs:
    id: str
    start: FloorPosition
    end: FloorPosition
    traversal_ticks: int
    noisy: bool = True
    door: Door | None = None

    def __post_init__(self) -> None:
        if self.start.building_id != self.end.building_id or self.start.floor_number == self.end.floor_number:
            raise ValueError("Stairs must connect different floors of the same building")
        if type(self.traversal_ticks) is not int or self.traversal_ticks < 1:
            raise ValueError("Stair traversal time must be a positive number of whole ticks")

    def traverse(
        self,
        origin: FloorPosition,
        clock: SimClock,
        on_arrival: Callable[[FloorPosition], None],
        badge_level: int | None = None, *, actor: Actor | None = None, events: EventBus | None = None,
    ) -> bool:
        if origin == self.start:
            destination = self.end
        elif origin == self.end:
            destination = self.start
        else:
            return False
        if self.door is not None:
            if self.door.controller is not None:
                if actor is None or events is None:
                    return False
                if not self.door.attempt_access(events, badge_ids=actor.badge_ids, from_room=actor.room_id):
                    return False
            elif not self.door.allows_access(badge_level):
                return False
        clock.schedule(self.traversal_ticks, lambda: on_arrival(destination))
        return True


class ElevatorState(Enum):
    IDLE = "idle"
    MOVING = "moving"
    DOORS_OPEN = "doors_open"
    MAINTENANCE = "maintenance"


@dataclass(frozen=True)
class ElevatorLayout:
    id: str
    landings: tuple[FloorPosition, ...]
    ticks_per_floor: int
    door_ticks: int
    badge_levels: dict[int, int] = field(default_factory=dict)
    starting_floor: int | None = None
    maintenance: bool = False

    def build(self, clock: SimClock) -> "Elevator":
        car = Elevator(self.id, self.landings, clock, ticks_per_floor=self.ticks_per_floor,
                       door_ticks=self.door_ticks, badge_levels=self.badge_levels)
        if self.starting_floor is not None:
            if self.starting_floor not in {landing.floor_number for landing in self.landings}:
                raise ValueError(f"Unknown starting floor for elevator {self.id}: {self.starting_floor}")
            car.current_floor = self.starting_floor
        car.set_maintenance(self.maintenance)
        return car


class Elevator:
    def __init__(
        self,
        id: str,
        landings: tuple[FloorPosition, ...],
        clock: SimClock,
        *,
        ticks_per_floor: int,
        door_ticks: int,
        badge_levels: Mapping[int, int] | None = None,
    ) -> None:
        floors = {landing.floor_number for landing in landings}
        if len(floors) < 2 or len(floors) != len(landings) or len({p.building_id for p in landings}) != 1:
            raise ValueError("Elevator landings must be on distinct floors of one building")
        if any(type(ticks) is not int or ticks < 1 for ticks in (ticks_per_floor, door_ticks)):
            raise ValueError("Elevator timings must be positive whole ticks")
        self._badge_levels = dict(badge_levels or {})
        if self._badge_levels.keys() - floors or any(level < 0 for level in self._badge_levels.values()):
            raise ValueError("Badge levels must be nonnegative and refer to served floors")
        self.id = id
        self.landings = landings
        self.current_floor = landings[0].floor_number
        self.state = ElevatorState.IDLE
        self._clock = clock
        self._floors = floors
        self._ticks_per_floor = ticks_per_floor
        self._door_ticks = door_ticks
        self._stops: deque[int] = deque()
        self._maintenance = False
        self._passengers: dict[int, list[tuple[Actor, Callable[[], None]]]] = {}

    def layout(self) -> ElevatorLayout:
        """Capture the car configuration and starting landing for a map."""
        return ElevatorLayout(self.id, self.landings, self._ticks_per_floor, self._door_ticks,
                              dict(self._badge_levels), self.current_floor, self._maintenance)

    def call(self, floor: int) -> bool:
        if self._maintenance or floor not in self._floors:
            return False
        if self.state is ElevatorState.DOORS_OPEN and floor == self.current_floor:
            return True
        if floor not in self._stops:
            self._stops.append(floor)
        if self.state is ElevatorState.IDLE:
            self._dispatch()
        return True

    def select_floor(self, floor: int, badge_level: int | None = None) -> bool:
        required = self._badge_levels.get(floor)
        if required is not None and (badge_level is None or badge_level < required):
            return False
        return self.call(floor)

    def _board(self, actor: Actor, origin: int, destination: int, on_arrival: Callable[[], None]) -> bool:
        if actor.in_transit or self.state is not ElevatorState.DOORS_OPEN or self.current_floor != origin:
            return False
        if origin == destination or not self.select_floor(destination, actor.badge_level):
            return False
        actor.in_transit = True
        self._passengers.setdefault(destination, []).append((actor, on_arrival))
        return True

    def set_maintenance(self, enabled: bool) -> None:
        """Discard waiting calls and finish any trip already in motion."""
        self._maintenance = enabled
        if enabled:
            if self.state is ElevatorState.MOVING:
                destination = self._stops[0]
                self._stops.clear()
                self._stops.append(destination)
            else:
                self._stops.clear()
            for floor in self._passengers.keys() - set(self._stops):
                for actor, _ in self._passengers.pop(floor):
                    actor.in_transit = False
            if self.state is ElevatorState.IDLE:
                self.state = ElevatorState.MAINTENANCE
        elif self.state is ElevatorState.MAINTENANCE:
            self.state = ElevatorState.IDLE

    def _dispatch(self) -> None:
        if self._maintenance:
            self.state = ElevatorState.MAINTENANCE
        elif not self._stops:
            self.state = ElevatorState.IDLE
        elif self._stops[0] == self.current_floor:
            self._arrive()
        else:
            self.state = ElevatorState.MOVING
            distance = abs(self._stops[0] - self.current_floor)
            self._clock.schedule(distance * self._ticks_per_floor, self._arrive)

    def _arrive(self) -> None:
        self.current_floor = self._stops.popleft()
        self.state = ElevatorState.DOORS_OPEN
        self._clock.schedule(self._door_ticks, self._dispatch)
        for actor, arrive in self._passengers.pop(self.current_floor, []):
            actor.in_transit = False
            arrive()


@dataclass(frozen=True)
class Floor:
    number: int
    room_ids: tuple[str, ...]
    grid: TileGrid | None = None


@dataclass(frozen=True)
class Building:
    id: str
    floors: tuple[Floor, ...]
    outdoor_zones: tuple[OutdoorZone, ...] = ()
    fences: tuple[Fence, ...] = ()

    def __post_init__(self) -> None:
        if len({floor.number for floor in self.floors}) != len(self.floors):
            raise ValueError(f"Duplicate floor number in building {self.id}")

        rooms = {room for floor in self.floors for room in floor.room_ids}
        zone_rooms = {zone.room_id for zone in self.outdoor_zones}
        if len(zone_rooms) != len(self.outdoor_zones) or not zone_rooms <= rooms:
            raise ValueError(f"Outdoor zones must identify distinct rooms in building {self.id}")
        boundaries: set[frozenset[str]] = set()
        for fence in self.fences:
            boundary = frozenset((fence.room_a_id, fence.room_b_id))
            if not boundary <= rooms or boundary.isdisjoint(zone_rooms):
                raise ValueError(f"A perimeter fence must border an outdoor zone in building {self.id}")
            if boundary in boundaries:
                raise ValueError(f"Duplicate perimeter fence in building {self.id}")
            boundaries.add(boundary)


@dataclass(frozen=True)
class Campus:
    buildings: tuple[Building, ...]
    stairs: tuple[Stairs, ...] = ()
    elevators: tuple[Elevator, ...] = ()

    def __post_init__(self) -> None:
        if len({building.id for building in self.buildings}) != len(self.buildings):
            raise ValueError("Duplicate building ID")
        seen: set[str] = set()
        for building in self.buildings:
            for floor in building.floors:
                for room in floor.room_ids:
                    if room in seen:
                        raise ValueError(f"Duplicate room assignment: {room}")
                    seen.add(room)

        if len({stair.id for stair in self.stairs}) != len(self.stairs):
            raise ValueError("Duplicate stairs ID")
        floors = {(building.id, floor.number) for building in self.buildings for floor in building.floors}
        for stair in self.stairs:
            for landing in (stair.start, stair.end):
                if (landing.building_id, landing.floor_number) not in floors:
                    raise ValueError(f"Unknown floor for stairs {stair.id}: {landing}")

        if len({car.id for car in self.elevators}) != len(self.elevators):
            raise ValueError("Duplicate elevator ID")
        for car in self.elevators:
            for landing in car.landings:
                if (landing.building_id, landing.floor_number) not in floors:
                    raise ValueError(f"Unknown floor for elevator {car.id}: {landing}")

    @classmethod
    def single_floor(cls, room_ids: tuple[str, ...]) -> "Campus":
        return cls((Building("main", (Floor(0, room_ids),)),))

    def position_in_room(self, room_id: str, x: int, y: int) -> FloorPosition:
        for building in self.buildings:
            for floor in building.floors:
                if room_id in floor.room_ids:
                    return FloorPosition(building.id, floor.number, x, y)
        raise KeyError(room_id)

    def landing_room(self, landing: FloorPosition) -> str | None:
        for building in self.buildings:
            if building.id == landing.building_id:
                for floor in building.floors:
                    if floor.number == landing.floor_number:
                        if landing.room_id in floor.room_ids:
                            return landing.room_id
                        if landing.room_id is None and len(floor.room_ids) == 1:
                            return floor.room_ids[0]
        return None

    def _at_landing(self, actor: Actor, landing: FloorPosition) -> bool:
        return (not actor.in_transit and actor.room_id == self.landing_room(landing)
                and actor.position == (landing.x, landing.y))

    @staticmethod
    def _arrive(actor: Actor, origin: FloorPosition, end: FloorPosition, room: str, events: EventBus) -> None:
        actor.in_transit = False
        actor.room_id = room
        actor.position = (end.x, end.y)
        events.publish(FloorChanged(actor.id, end.building_id, origin.floor_number, end.floor_number))

    def use_stairs(self, actor: Actor, stairs: Stairs, clock: SimClock, events: EventBus) -> bool:
        if stairs not in self.stairs:
            return False
        origin, end = stairs.start, stairs.end
        if not self._at_landing(actor, origin):
            origin, end = end, origin
            if not self._at_landing(actor, origin):
                return False
        room = self.landing_room(end)
        if room is None or not stairs.traverse(
            origin, clock, lambda landing: self._arrive(actor, origin, landing, room, events), actor.badge_level,
            actor=actor, events=events,
        ):
            return False
        actor.in_transit = True
        events.publish(StairsUsed(actor.id, stairs.id, origin.floor_number, end.floor_number, stairs.noisy))
        return True

    def call_elevator(self, actor: Actor, car: Elevator, events: EventBus) -> bool:
        if car in self.elevators:
            for landing in car.landings:
                if self._at_landing(actor, landing) and car.call(landing.floor_number):
                    events.publish(ElevatorCalled(actor.id, car.id, landing.floor_number))
                    return True
        return False

    def ride_elevator(self, actor: Actor, car: Elevator, floor: int, events: EventBus) -> bool:
        if car not in self.elevators:
            return False
        origin = next((p for p in car.landings if self._at_landing(actor, p)), None)
        end = next((p for p in car.landings if p.floor_number == floor), None)
        if origin is None or end is None or (room := self.landing_room(end)) is None:
            return False
        return car._board(actor, origin.floor_number, floor, lambda: self._arrive(actor, origin, end, room, events))
