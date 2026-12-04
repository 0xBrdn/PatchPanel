from __future__ import annotations


from collections import deque
from dataclasses import dataclass
from math import isfinite
from pathlib import Path

import msgspec

from patchpanel.core.loader import SchemaError, load_yaml
from patchpanel.siem.store import EventStore, Record, compile_query


class Rule(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    id: str
    query: str
    threshold: int
    window_seconds: float
    suppression_seconds: float = 0

    def __post_init__(self) -> None:
        if not self.id.strip() or self.threshold < 1:
            raise ValueError("Rules require an ID and a positive threshold")
        if not isfinite(self.window_seconds) or self.window_seconds <= 0:
            raise ValueError("Rule windows must be finite and positive")
        if not isfinite(self.suppression_seconds) or self.suppression_seconds < 0:
            raise ValueError("Rule suppression must be finite and nonnegative")


class RuleSet(msgspec.Struct, forbid_unknown_fields=True):
    rules: tuple[Rule, ...]


@dataclass(frozen=True)
class Detection:
    rule_id: str
    trigger: Record
    count: int


class RuleEngine:
    def __init__(self, rules: tuple[Rule, ...]) -> None:
        if len({rule.id for rule in rules}) != len(rules):
            raise ValueError("Rule IDs must be unique")
        self._rules = [(rule, compile_query(rule.query)) for rule in rules]

    @classmethod
    def from_yaml(cls, path: Path) -> RuleEngine:
        data = load_yaml(path)
        try:
            return cls(msgspec.convert(data, RuleSet).rules)
        except ValueError as error:
            raise SchemaError(f"{path}: {error}") from error

    @classmethod
    def baseline(cls) -> RuleEngine:
        return cls.from_yaml(Path(__file__).with_name("baseline.yaml"))

    def evaluate(self, store: EventStore) -> list[Detection]:
        """Replay the store in event time using windows (now - window, now]."""
        detections = []
        windows: dict[str, deque[float]] = {rule.id: deque() for rule, _ in self._rules}
        suppressed_until: dict[str, float] = {}
        for record in store.query():
            now = record.timestamp
            for rule, matches in self._rules:
                if not matches(record):
                    continue
                window = windows[rule.id]
                while window and window[0] <= now - rule.window_seconds:
                    window.popleft()
                window.append(now)
                if len(window) >= rule.threshold and now >= suppressed_until.get(rule.id, float("-inf")):
                    detections.append(Detection(rule.id, record, len(window)))
                    suppressed_until[rule.id] = now + rule.suppression_seconds
        return detections
