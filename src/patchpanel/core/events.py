from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class PortRef:
    owner_id: str
    port_id: str | None = None


@dataclass(frozen=True)
class CablePlugged:
    cable_id: str
    port: PortRef


@dataclass(frozen=True)
class CableUnplugged:
    cable_id: str
    port: PortRef


@dataclass(frozen=True)
class DoorAccessed:
    door_id: str
    granted: bool


@dataclass(frozen=True)
class LinkStateChanged:
    port: PortRef
    link_up: bool


type PhysicalEvent = CablePlugged | CableUnplugged | DoorAccessed | LinkStateChanged


class EventBus:
    def __init__(self) -> None:
        self._listeners: list[Callable[[PhysicalEvent], None]] = []

    def subscribe(self, listener: Callable[[PhysicalEvent], None]) -> None:
        self._listeners.append(listener)

    def publish(self, event: PhysicalEvent) -> None:
        for listener in tuple(self._listeners):
            listener(event)
