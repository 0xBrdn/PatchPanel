import ast
import operator
from bisect import bisect_left, insort_right
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from math import isfinite
from operator import attrgetter
from types import MappingProxyType


type Scalar = str | int | float | bool


@dataclass(frozen=True)
class Record:
    timestamp: float
    source: str
    host: str
    kind: str
    fields: Mapping[str, Scalar]

    def __post_init__(self) -> None:
        if not isfinite(self.timestamp):
            raise ValueError("Expected a finite timestamp")
        object.__setattr__(self, "fields", MappingProxyType(dict(self.fields)))

    def value(self, name: str) -> Scalar | None:
        if name in ("timestamp", "source", "host", "kind"):
            return getattr(self, name)
        return self.fields.get(name)


def _predicate(node: ast.expr) -> Callable[[Record], bool]:
    if isinstance(node, ast.BoolOp):
        terms = [_predicate(child) for child in node.values]
        combine = all if isinstance(node.op, ast.And) else any
        return lambda record: combine(term(record) for term in terms)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        term = _predicate(node.operand)
        return lambda record: not term(record)
    if isinstance(node, ast.Compare) and isinstance(node.left, ast.Name) and len(node.ops) == 1:
        name = node.left.id
        right = node.comparators[0]
        comparisons = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
                       ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge}
        compare = comparisons.get(type(node.ops[0]))
        if compare and isinstance(right, ast.Constant) and isinstance(right.value, (str, int, float)):
            def matches(record: Record) -> bool:
                value = record.value(name)
                try:
                    return value is not None and compare(value, right.value)
                except TypeError:
                    return False
            return matches
    raise ValueError("Expected field comparisons joined by and, or, or not")


def compile_query(expression: str) -> Callable[[Record], bool]:
    try:
        return _predicate(ast.parse(expression.strip(), mode="eval").body)
    except SyntaxError as error:
        raise ValueError("Invalid event query") from error


class EventStore:
    def __init__(self) -> None:
        self._records: list[Record] = []

    def __len__(self) -> int:
        return len(self._records)

    def add(self, record: Record) -> None:
        insort_right(self._records, record, key=attrgetter("timestamp"))

    def query(self, expression: str = "", *, start: float | None = None, end: float | None = None) -> list[Record]:
        """Match records in [start, end), ordered by time and then arrival."""
        matches = compile_query(expression) if expression.strip() else None
        key = attrgetter("timestamp")
        first = 0 if start is None else bisect_left(self._records, start, key=key)
        last = len(self._records) if end is None else bisect_left(self._records, end, key=key)
        return [r for r in self._records[first:last] if matches is None or matches(r)]
