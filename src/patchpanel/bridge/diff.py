from collections.abc import Callable
from time import monotonic

from patchpanel.bridge.schema import Diff, Entity, EntityKind, EntityRef, Snapshot
from patchpanel.bridge.snapshot import SCHEMA_VERSION, build_snapshot
from patchpanel.core.topology import World

DIFF_HZ = 30
DIFF_INTERVAL_SECONDS = 1.0 / DIFF_HZ


def compute_diff(previous: Snapshot, current: Snapshot, seq: int) -> Diff:
    """Compute a Diff of changed and removed entities between two snapshots."""
    if seq < 0:
        raise ValueError("Sequence number must be nonnegative")
    prev_map = {(entity.kind, entity.id): entity for entity in previous.entities}
    curr_map = {(entity.kind, entity.id): entity for entity in current.entities}
    changed = tuple(
        entity for key, entity in curr_map.items() if prev_map.get(key) != entity
    )
    removed = tuple(
        EntityRef(kind, entity_id)
        for kind, entity_id in prev_map
        if (kind, entity_id) not in curr_map
    )
    return Diff(SCHEMA_VERSION, seq, changed, removed)


class DiffEngine:
    """Emit changed-only bridge Diffs at a fixed maximum rate with monotonic seq."""

    def __init__(
        self,
        *,
        hz: int = DIFF_HZ,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        if hz <= 0:
            raise ValueError("Diff rate must be positive")
        self._interval = 1.0 / hz
        self._clock = clock
        self._seq = 0
        self._baseline: dict[tuple[EntityKind, str], Entity] | None = None
        self._last_tick: float | None = None

    @property
    def seq(self) -> int:
        return self._seq

    def begin(self, world: World) -> Snapshot:
        """Capture the baseline Snapshot and advance the monotonic sequence counter."""
        snapshot = build_snapshot(world, seq=self._seq)
        self._baseline = {(entity.kind, entity.id): entity for entity in snapshot.entities}
        self._last_tick = self._clock()
        self._seq += 1
        return snapshot

    def tick(self, world: World, *, force: bool = False) -> Diff | None:
        """Emit a Diff of changed/removed entities if the 30 Hz interval has elapsed."""
        if self._baseline is None:
            raise RuntimeError("DiffEngine.begin(world) must be called before tick(world)")
        now = self._clock()
        if not force and self._last_tick is not None and now - self._last_tick < self._interval:
            return None

        self._last_tick = now
        current = build_snapshot(world, seq=self._seq)
        curr_map = {(entity.kind, entity.id): entity for entity in current.entities}
        changed = tuple(
            entity for key, entity in curr_map.items() if self._baseline.get(key) != entity
        )
        removed = tuple(
            EntityRef(kind, entity_id)
            for kind, entity_id in self._baseline
            if (kind, entity_id) not in curr_map
        )
        self._baseline = curr_map
        if not changed and not removed:
            return None

        diff = Diff(SCHEMA_VERSION, self._seq, changed, removed)
        self._seq += 1
        return diff
