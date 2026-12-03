from dataclasses import dataclass
from enum import StrEnum
from math import isfinite


class SuspicionTier(StrEnum):
    CALM = "calm"
    CURIOUS = "curious"
    SUSPICIOUS = "suspicious"
    ALERTED = "alerted"


@dataclass
class SuspicionMeter:
    score: float = 0.0
    decay_per_second: float = 1.0

    def __post_init__(self) -> None:
        if not 0 <= self.score <= 100:
            raise ValueError("Suspicion score must be between 0 and 100")
        if not isfinite(self.decay_per_second) or self.decay_per_second < 0:
            raise ValueError("Suspicion decay rate must be finite and nonnegative")

    @property
    def tier(self) -> SuspicionTier:
        if self.score >= 75:
            return SuspicionTier.ALERTED
        if self.score >= 50:
            return SuspicionTier.SUSPICIOUS
        if self.score >= 25:
            return SuspicionTier.CURIOUS
        return SuspicionTier.CALM

    def accumulate(self, points: float) -> None:
        if not isfinite(points) or points < 0:
            raise ValueError("Suspicion points must be finite and nonnegative")
        self.score = min(100.0, self.score + points)

    def decay(self, elapsed_seconds: float) -> None:
        if not isfinite(elapsed_seconds) or elapsed_seconds < 0:
            raise ValueError("Elapsed simulation time must be finite and nonnegative")
        self.score = max(0.0, self.score - elapsed_seconds * self.decay_per_second)
