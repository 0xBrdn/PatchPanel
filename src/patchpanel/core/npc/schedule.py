from dataclasses import dataclass
from datetime import time
from itertools import combinations
from pathlib import Path
import re

import msgspec

from patchpanel.core.loader import SchemaError, load_yaml

_CLOCK_TIME = re.compile(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]")


@dataclass(frozen=True)
class ScheduleBlock:
    start: str
    end: str
    goal: str

    def __post_init__(self) -> None:
        if not _CLOCK_TIME.fullmatch(self.start) or not _CLOCK_TIME.fullmatch(self.end):
            raise ValueError("Schedule times must use 24-hour HH:MM")
        if self.start == self.end:
            raise ValueError(f"Schedule block has identical endpoints at {self.start}")
        if not self.goal.strip():
            raise ValueError("Schedule goal cannot be blank")

    def contains(self, clock_time: str) -> bool:
        if self.start < self.end:
            return self.start <= clock_time < self.end
        return clock_time >= self.start or clock_time < self.end


@dataclass(frozen=True)
class Schedule:
    blocks: tuple[ScheduleBlock, ...]

    def __post_init__(self) -> None:
        for first, second in combinations(self.blocks, 2):
            if first.contains(second.start) or second.contains(first.start):
                raise ValueError(f"Overlapping schedule blocks starting at {first.start} and {second.start}")

    def goal_at(self, when: time) -> str | None:
        minute = f"{when.hour:02}:{when.minute:02}"
        return next((block.goal for block in self.blocks if block.contains(minute)), None)


def load_schedule(path: Path) -> Schedule:
    """Load daily blocks with quoted HH:MM endpoints and a goal identifier."""
    data = load_yaml(path)
    try:
        return msgspec.convert(data, Schedule)
    except ValueError as error:
        raise SchemaError(f"{path}: {error}") from error
