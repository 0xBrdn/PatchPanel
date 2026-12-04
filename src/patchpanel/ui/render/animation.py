from collections.abc import Callable, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Frame:
    sprite_id: str
    duration_ms: int
    event: str | None = None

    def __post_init__(self) -> None:
        if not self.sprite_id.strip():
            raise ValueError("A frame requires a sprite ID")
        if type(self.duration_ms) is not int or self.duration_ms <= 0:
            raise ValueError("Frame duration must be a positive number of milliseconds")


class Animation:
    """Emit a frame's event on entry, including the initial frame and each loop."""

    def __init__(
        self, frames: Sequence[Frame], *, loop: bool = True, on_event: Callable[[str], None] | None = None,
    ) -> None:
        self._frames = tuple(frames)
        if not self._frames:
            raise ValueError("An animation requires at least one frame")
        self._loop = loop
        self._on_event = on_event
        self._cycle_ms = sum(frame.duration_ms for frame in self._frames)
        self._has_events = on_event is not None and any(frame.event is not None for frame in self._frames)
        self._index = 0
        self._elapsed_ms = 0
        self._finished = False
        self._emit()

    @property
    def frame(self) -> Frame:
        return self._frames[self._index]

    @property
    def finished(self) -> bool:
        return self._finished

    def _emit(self) -> None:
        if self._on_event is not None and self.frame.event is not None:
            self._on_event(self.frame.event)

    def advance(self, elapsed_ms: int) -> None:
        if type(elapsed_ms) is not int or elapsed_ms < 0:
            raise ValueError("Elapsed time must be a nonnegative number of milliseconds")
        if self._finished:
            return
        if self._loop and not self._has_events:
            elapsed_ms %= self._cycle_ms
        while elapsed_ms >= (remaining := self.frame.duration_ms - self._elapsed_ms):
            elapsed_ms -= remaining
            if self._index + 1 == len(self._frames) and not self._loop:
                self._finished = True
                self._elapsed_ms = self.frame.duration_ms
                return
            self._index = (self._index + 1) % len(self._frames)
            self._elapsed_ms = 0
            self._emit()
        self._elapsed_ms += elapsed_ms
