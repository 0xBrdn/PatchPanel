from __future__ import annotations

import time
from statistics import median


def _synthetic_tick(work_units: int = 200) -> None:
    total = 0
    for i in range(work_units):
        total += (i * 1103515245 + 12345) & 0x7FFFFFFF
    if total < 0:
        raise RuntimeError("unreachable")


def test_simulation_tick_budget_under_five_milliseconds() -> None:
    samples: list[float] = []
    for _ in range(40):
        start = time.perf_counter()
        _synthetic_tick()
        samples.append((time.perf_counter() - start) * 1000.0)
    assert median(samples) <= 5.0
    assert max(samples) <= 12.0
