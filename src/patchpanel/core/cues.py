"""Validate optional sound declarations in scenario documents without a mixer."""
from dataclasses import fields

import msgspec

from patchpanel.core import events
from patchpanel.core.assets import NonBlank
from patchpanel.core.detection.level import DetectionLevelChanged
from patchpanel.core.events import Event


class Cue(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    event: NonBlank
    sound: NonBlank
    when: dict[str, str | bool | int] = msgspec.field(default_factory=dict)


def validate_cues(cues: tuple[Cue, ...]) -> None:
    for cue in cues:
        event = DetectionLevelChanged if cue.event == "DetectionLevelChanged" else getattr(events, cue.event, None)
        if not isinstance(event, type) or not issubclass(event, Event) or event is Event:
            raise ValueError(f"Unknown audio event: {cue.event}")
        unknown = cue.when.keys() - {field.name for field in fields(event)}
        if unknown:
            raise ValueError(f"Unknown fields for {cue.event}: {', '.join(sorted(unknown))}")
