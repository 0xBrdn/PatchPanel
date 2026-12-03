from collections.abc import Callable
from heapq import heappop, heappush
from itertools import count
from math import isfinite


class SimClock:
    def __init__(self, tick_seconds: float = 1 / 60) -> None:
        if not isfinite(tick_seconds) or tick_seconds <= 0:
            raise ValueError("Tick duration must be finite and positive")
        self._tick_seconds = tick_seconds
        self._tick = 0
        self._order = count()
        self._pending: list[tuple[int, int, Callable[[], None]]] = []

    @property
    def tick(self) -> int:
        return self._tick

    @property
    def tick_seconds(self) -> float:
        return self._tick_seconds

    @property
    def sim_time(self) -> float:
        """Elapsed simulation time in seconds."""
        return self._tick * self._tick_seconds

    def schedule(self, delay_ticks: int, callback: Callable[[], None]) -> None:
        """Run a callback after a whole number of ticks, in registration order for ties."""
        if not isinstance(delay_ticks, int) or delay_ticks < 1:
            raise ValueError("Delay must be a positive number of whole ticks")
        heappush(self._pending, (self._tick + delay_ticks, next(self._order), callback))

    def advance(self) -> None:
        """Advance one tick and run all callbacks due."""
        self._tick += 1
        while self._pending and self._pending[0][0] <= self._tick:
            _, _, callback = heappop(self._pending)
            callback()
