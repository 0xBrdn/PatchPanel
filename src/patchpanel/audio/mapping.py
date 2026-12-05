from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import fields
from pathlib import Path
from typing import Self

import msgspec

from patchpanel.audio.manifest import SoundBank
from patchpanel.core import events
from patchpanel.core.assets import NonBlank
from patchpanel.core.detection.level import DetectionLevelChanged
from patchpanel.core.events import Event, EventBus, FootstepEmitted
from patchpanel.core.spatial.grid import Surface
from patchpanel.core.spatial.noise import MovementMode, footstep_level
from patchpanel.core.loader import SchemaError, load_yaml


_LOUDEST_STEP = max(footstep_level(surface, mode) for surface in Surface for mode in MovementMode)


class Cue(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    event: NonBlank
    sound: NonBlank
    when: dict[str, str | bool | int] = msgspec.field(default_factory=dict)


class SoundMapping:
    def __init__(self, cues: tuple[Cue, ...]) -> None:
        self._cues: dict[type[Event], list[Cue]] = {}
        for cue in cues:
            event = DetectionLevelChanged if cue.event == "DetectionLevelChanged" else getattr(events, cue.event, None)
            if not isinstance(event, type) or not issubclass(event, Event) or event is Event:
                raise ValueError(f"Unknown audio event: {cue.event}")
            unknown = cue.when.keys() - {field.name for field in fields(event)}
            if unknown:
                raise ValueError(f"Unknown fields for {cue.event}: {', '.join(sorted(unknown))}")
            self._cues.setdefault(event, []).append(cue)

    def with_overrides(self, cues: tuple[Cue, ...]) -> Self:
        return type(self)((*cues, *(cue for group in self._cues.values() for cue in group)))

    @classmethod
    def load(cls, path: Path) -> Self:
        data = load_yaml(path)
        try:
            return cls(msgspec.convert(data.get("cues"), tuple[Cue, ...]))
        except ValueError as error:
            raise SchemaError(f"{path}: {error}") from error

    @contextmanager
    def listen(self, bus: EventBus, bank: SoundBank, *,
               caption: Callable[[str], None] | None = None) -> Iterator[None]:
        def on_event(event: Event) -> None:
            for cue in self._cues.get(type(event), ()):
                if cue.sound in bank.sounds and all(getattr(event, key) == value for key, value in cue.when.items()):
                    gain = min(1.0, event.level / _LOUDEST_STEP) if isinstance(event, FootstepEmitted) else 1.0
                    bank.play(cue.sound, gain=gain)
                    if caption is not None:
                        caption(cue.sound)
                    break

        bus.subscribe(on_event)
        try:
            yield
        finally:
            bus.unsubscribe(on_event)
