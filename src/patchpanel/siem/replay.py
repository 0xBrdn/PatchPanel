from functools import partial
from pathlib import Path
from typing import Annotated, Literal

import msgspec

from patchpanel.core.clock import SimClock
from patchpanel.core.events import EventBus
from patchpanel.core.loader import SchemaError, load_yaml
from patchpanel.siem.edr import EndpointEvent


class Observation(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    tick: Annotated[int, msgspec.Meta(ge=1)]
    host: Annotated[str, msgspec.Meta(min_length=1)]
    kind: Literal["share_impact_reported", "additional_host_reported"]
    subject: Annotated[str, msgspec.Meta(min_length=1)]


class TelemetryReplay(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    observations: tuple[Observation, ...]

    @classmethod
    def from_yaml(cls, path: Path) -> "TelemetryReplay":
        try:
            return msgspec.convert(load_yaml(path), cls)
        except msgspec.ValidationError as error:
            raise SchemaError(f"{path}: {error}") from error

    @classmethod
    def ransomware_exercise(cls) -> "TelemetryReplay":
        return cls.from_yaml(Path(__file__).with_name("ransomware_exercise.yaml"))

    def start(self, clock: SimClock, events: EventBus) -> None:
        for report in self.observations:
            event = EndpointEvent(report.host, report.kind, report.subject, exercise=True)
            clock.schedule(report.tick, partial(events.publish, event))
