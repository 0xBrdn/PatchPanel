from collections.abc import Callable
from dataclasses import dataclass
from typing import overload

from patchpanel.core.spatial.grid import Position, Surface
from patchpanel.core.spatial.noise import MovementMode


class Event:
    """Base class for events published on the simulation bus."""


@dataclass(frozen=True)
class PortRef:
    owner_id: str
    port_id: str | None = None


@dataclass(frozen=True)
class CablePlugged(Event):
    cable_id: str
    port: PortRef


@dataclass(frozen=True)
class CableUnplugged(Event):
    cable_id: str
    port: PortRef


@dataclass(frozen=True)
class BadgeScanned(Event):
    door_id: str
    badge_id: str | None
    credential_id: str | None
    from_room: str | None
    tick: int
    granted: bool
    reason: str


@dataclass(frozen=True)
class DoorAccessed(Event):
    door_id: str
    granted: bool


@dataclass(frozen=True)
class LinkStateChanged(Event):
    port: PortRef
    link_up: bool


@dataclass(frozen=True)
class FloorChanged(Event):
    actor_id: str
    building_id: str
    from_floor: int
    to_floor: int


@dataclass(frozen=True)
class ElevatorCalled(Event):
    actor_id: str
    elevator_id: str
    floor_number: int


@dataclass(frozen=True)
class StairsUsed(Event):
    actor_id: str
    stairs_id: str
    from_floor: int
    to_floor: int
    noisy: bool


@dataclass(frozen=True)
class NoiseEmitted(Event):
    source_id: str
    room_id: str
    position: Position
    level: float


@dataclass(frozen=True)
class FootstepEmitted(NoiseEmitted):
    surface: Surface
    mode: MovementMode


@dataclass(frozen=True)
class CameraHeartbeatLost(Event):
    camera_id: str
    room_id: str
    position: Position
    last_seen_tick: int


@dataclass(frozen=True)
class CameraDetected(Event):
    camera_id: str
    actor_id: str
    room_id: str
    position: Position
    tick: int


@dataclass(frozen=True)
class AlertRaised(Event):
    witness_id: str
    trigger: str
    room_id: str
    position: Position
    observed_tick: int


@dataclass(frozen=True)
class GadgetUsed(Event):
    actor_id: str
    gadget_id: str
    room_id: str
    position: Position
    detectable: bool



@dataclass(frozen=True)
class JackSnap(Event):
    jack_id: str = ""


@dataclass(frozen=True)
class PlugSequence(Event):
    port_id: str = ""


@dataclass(frozen=True)
class BadgeFlash(Event):
    granted: bool = False


@dataclass(frozen=True)
class ObjectivePulse(Event):
    target_id: str = ""


@dataclass(frozen=True)
class ToastShown(Event):
    message: str = ""


@dataclass(frozen=True)
class UiClick(Event):
    widget: str = ""


type PhysicalEvent = CablePlugged | CableUnplugged | DoorAccessed | LinkStateChanged


class EventBus:
    def __init__(self) -> None:
        self._listeners: list[tuple[type[Event], Callable[..., None]]] = []

    @overload
    def subscribe(self, listener: Callable[..., None]) -> None: ...

    @overload
    def subscribe[E: Event](self, event_type: type[E], listener: Callable[[E], None]) -> None: ...

    def subscribe(
        self,
        event_type: type[Event] | Callable[..., None] = Event,
        listener: Callable[..., None] | None = None,
    ) -> None:
        """Subscribe to a type and its subclasses, or to all events with a listener alone."""
        if listener is None:
            if isinstance(event_type, type) and issubclass(event_type, Event):
                raise TypeError("An event type requires a listener")
            self._listeners.append((Event, event_type))
        elif isinstance(event_type, type) and issubclass(event_type, Event):
            self._listeners.append((event_type, listener))
        else:
            raise TypeError("Expected an Event subclass")

    def unsubscribe(self, listener: Callable[..., None]) -> None:
        self._listeners = [(kind, callback) for kind, callback in self._listeners if callback != listener]

    def publish(self, event: Event) -> None:
        for event_type, listener in tuple(self._listeners):
            if isinstance(event, event_type):
                listener(event)
