from dataclasses import dataclass
from enum import StrEnum

from patchpanel.core.events import Event, EventBus


class DetectionTier(StrEnum):
    NORMAL = "normal"
    ELEVATED = "elevated"
    LOCKDOWN = "lockdown"


@dataclass(frozen=True)
class DetectionLevelChanged(Event):
    previous_level: int
    level: int
    tier: DetectionTier


class DetectionMeter:
    def __init__(self, limit: int, events: EventBus) -> None:
        if type(limit) is not int or limit <= 0:
            raise ValueError("Detection limit must be a positive integer")
        self._limit = limit
        self._noise = 0
        self._events = events

    @property
    def noise(self) -> int:
        return self._noise

    @property
    def limit(self) -> int:
        return self._limit

    @property
    def level(self) -> int:
        return 100 * self._noise // self._limit

    @property
    def tier(self) -> DetectionTier:
        if self.level == 100:
            return DetectionTier.LOCKDOWN
        if self.level >= 50:
            return DetectionTier.ELEVATED
        return DetectionTier.NORMAL

    def add_noise(self, points: int) -> None:
        if type(points) is not int or points < 0:
            raise ValueError("Noise points must be a nonnegative integer")
        self._set_noise(min(self._limit, self._noise + points))

    def cool_down(self, points: int) -> None:
        if type(points) is not int or points < 0:
            raise ValueError("Cooldown must be a nonnegative integer")
        if self.tier != DetectionTier.LOCKDOWN:
            self._set_noise(max(0, self._noise - points))

    def _set_noise(self, noise: int) -> None:
        previous = self.level
        self._noise = noise
        if self.level != previous:
            self._events.publish(DetectionLevelChanged(previous, self.level, self.tier))
