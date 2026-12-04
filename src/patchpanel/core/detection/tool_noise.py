from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Annotated

import msgspec

from patchpanel.core.events import Event
from patchpanel.core.loader import load_yaml


type Points = Annotated[int, msgspec.Meta(ge=0)]


class NoiseProfile(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    network: Points
    log_artifacts: Points
    edr: Points


@dataclass(frozen=True)
class ToolObserved(Event):
    host: str
    tool: str
    profile: NoiseProfile


@cache
def tool_profiles() -> dict[str, NoiseProfile]:
    data = load_yaml(Path(__file__).with_name("tool_noise.yaml"))
    return msgspec.convert(data, dict[str, NoiseProfile])
