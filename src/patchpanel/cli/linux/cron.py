from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from math import ceil

from patchpanel.core.clock import SimClock


def _field(field: str, low: int, high: int) -> set[int]:
    values: set[int] = set()
    for part in field.split(","):
        span, slash, stride = part.partition("/")
        step = int(stride) if slash else 1
        if span == "*":
            start, end = low, high
        else:
            first, dash, last = span.partition("-")
            start = int(first)
            end = int(last) if dash else start
        if not low <= start <= end <= high or step < 1:
            raise ValueError("Invalid cron field")
        values.update(range(start, end + 1, step))
    return values


def _entry(line: str) -> tuple[Callable[[datetime], bool], str]:
    minute, hour, day, month, weekday, command = line.split(maxsplit=5)
    minutes = _field(minute, 0, 59)
    hours = _field(hour, 0, 23)
    days = _field(day, 1, 31)
    months = _field(month, 1, 12)
    weekdays = {value % 7 for value in _field(weekday, 0, 7)}

    def matches(now: datetime) -> bool:
        dom = now.day in days
        dow = now.isoweekday() % 7 in weekdays
        date_matches = dom and dow if day.startswith("*") or weekday.startswith("*") else dom or dow
        return now.minute in minutes and now.hour in hours and now.month in months and date_matches

    return matches, command


class Cron:
    def __init__(self, clock: SimClock) -> None:
        self.clock = clock
        self.tables: dict[str, str] = {}
        self._jobs: dict[str, list[tuple[Callable[[datetime], bool], str, Callable[[str], None]]]] = {}
        self._pending = False

    def install(self, user: str, source: str, run: Callable[[str], None]) -> None:
        jobs = []
        for number, line in enumerate(source.splitlines(), 1):
            if line.strip() and not line.lstrip().startswith("#"):
                try:
                    matches, command = _entry(line)
                except ValueError as error:
                    raise ValueError(f"Invalid crontab entry on line {number}") from error
                jobs.append((matches, command, run))
        self._jobs[user] = jobs
        self.tables[user] = source
        if jobs and not self._pending:
            self._schedule(int(self.clock.sim_time // 60) + 1)

    def _schedule(self, minute: int) -> None:
        def fire() -> None:
            current = int(self.clock.sim_time // 60)
            for index in range(minute, current + 1):
                now = datetime(1970, 1, 1, tzinfo=UTC) + timedelta(minutes=index)
                for jobs in tuple(self._jobs.values()):
                    for matches, command, run in jobs:
                        if matches(now):
                            run(command)
            self._pending = False
            if any(self._jobs.values()):
                self._schedule(current + 1)

        self._pending = True
        target = ceil(minute * 60 / self.clock.tick_seconds)
        self.clock.schedule(max(1, target - self.clock.tick), fire)
