from collections import deque
from collections.abc import Callable, Iterable, Mapping
from dataclasses import fields as dataclass_fields, is_dataclass
from enum import Enum

from patchpanel.bridge.schema import Event as BridgeEvent
from patchpanel.bridge.snapshot import SCHEMA_VERSION
from patchpanel.core.events import Event as SimEvent, EventBus


def _serialize_value(value: object) -> object:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Enum):
        return _serialize_value(value.value)
    if is_dataclass(value) and not isinstance(value, type):
        return {
            field.name: _serialize_value(getattr(value, field.name))
            for field in dataclass_fields(value)
        }
    if isinstance(value, Mapping):
        return {str(key): _serialize_value(item) for key, item in value.items()}
    if isinstance(value, (tuple, list, set, frozenset)):
        return [_serialize_value(item) for item in value]
    raise TypeError(f"Unsupported event field type: {type(value).__name__}")


def map_bus_event(event: SimEvent, seq: int) -> BridgeEvent:
    """Convert a simulation EventBus event into a versioned bridge Event message."""
    if seq < 0:
        raise ValueError("Sequence number must be nonnegative")
    if is_dataclass(event) and not isinstance(event, type):
        fields = {
            field.name: _serialize_value(getattr(event, field.name))
            for field in dataclass_fields(event)
        }
    else:
        fields = {}
    return BridgeEvent(SCHEMA_VERSION, seq, type(event).__name__, fields)


class EventForwarder:
    """Subscribe to a V2 EventBus and forward events as bridge Event messages."""

    def __init__(
        self,
        bus: EventBus,
        on_event: Callable[[BridgeEvent], None] | None = None,
        *,
        event_types: Iterable[type[SimEvent]] | None = None,
        seq_source: Callable[[], int] | None = None,
    ) -> None:
        self._bus = bus
        self._on_event = on_event
        self._seq_source = seq_source
        self._seq = 0
        self._queue: deque[BridgeEvent] = deque()
        self._closed = False

        types = tuple(event_types) if event_types is not None else (SimEvent,)
        for event_type in types:
            if not (isinstance(event_type, type) and issubclass(event_type, SimEvent)):
                raise TypeError(f"Expected Event subclass, got {event_type!r}")
        self._event_types = types
        for event_type in self._event_types:
            self._bus.subscribe(event_type, self._handle_event)

    def _next_seq(self) -> int:
        if self._seq_source is not None:
            return self._seq_source()
        seq = self._seq
        self._seq += 1
        return seq

    def _handle_event(self, event: SimEvent) -> None:
        if self._closed:
            return
        message = map_bus_event(event, self._next_seq())
        if self._on_event is not None:
            self._on_event(message)
        else:
            self._queue.append(message)

    def drain(self) -> tuple[BridgeEvent, ...]:
        """Return and clear buffered bridge events when no callback is configured."""
        items = tuple(self._queue)
        self._queue.clear()
        return items

    def close(self) -> None:
        """Unsubscribe from the EventBus (idempotent)."""
        if self._closed:
            return
        self._closed = True
        self._bus.unsubscribe(self._handle_event)

    def __enter__(self) -> "EventForwarder":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
