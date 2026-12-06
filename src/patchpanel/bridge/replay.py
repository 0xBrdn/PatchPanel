from collections.abc import Callable, Iterable, Mapping

from patchpanel.bridge.commands import CommandDispatcher
from patchpanel.bridge.schema import Command, Diff, Snapshot
from patchpanel.bridge.snapshot import build_snapshot
from patchpanel.bridge.terminal import TerminalChannel
from patchpanel.bridge.validation import CommandIntake, encode_message
from patchpanel.core.spatial.grid import TileGrid
from patchpanel.core.topology import World


def encode_command_log(commands: Iterable[Command]) -> bytes:
    """Serialize a sequence of bridge Commands as newline-delimited JSON."""
    return b"\n".join(encode_message(command) for command in commands)


def decode_command_log(data: bytes) -> tuple[Command, ...]:
    """Decode and validate a newline-delimited JSON command log."""
    intake = CommandIntake(clock=lambda: 0.0)
    commands: list[Command] = []
    for line in data.splitlines():
        if not line.strip():
            continue
        # Reset per-second rate window per log entry? No: replay logs may contain >10 commands;
        # validate schema/size via CommandIntake with advancing clock so offline logs aren't rate-limited.
        commands.append(intake.decode(line))
    return tuple(commands)


def decode_command_log_strict(data: bytes) -> tuple[Command, ...]:
    """Decode a newline-delimited JSON command log with strict schema and size checks."""
    now = 0.0

    def advancing_clock() -> float:
        nonlocal now
        now += 1.0
        return now

    intake = CommandIntake(clock=advancing_clock)
    return tuple(intake.decode(line) for line in data.splitlines() if line.strip())


def apply_diff(snapshot: Snapshot, diff: Diff) -> Snapshot:
    """Apply a Diff onto a Snapshot to reconstruct the updated client Snapshot."""
    entities = {(entity.kind, entity.id): entity for entity in snapshot.entities}
    for ref in diff.removed:
        entities.pop((ref.kind, ref.id), None)
    for entity in diff.changed:
        entities[(entity.kind, entity.id)] = entity
    ordered = tuple(entities[key] for key in sorted(entities))
    return Snapshot(diff.schema_version, diff.seq, ordered)


def replay_commands(
    world_factory: Callable[[], World],
    log: Iterable[Command] | bytes,
    *,
    actor_id: str | None = None,
    grids: Mapping[str, TileGrid] | None = None,
    terminal_factory: Callable[[World], TerminalChannel] | None = None,
) -> Snapshot:
    """Replay a command log onto a fresh World and return the resulting Snapshot."""
    commands = decode_command_log_strict(log) if isinstance(log, (bytes, bytearray)) else tuple(log)
    world = world_factory()
    terminal = terminal_factory(world) if terminal_factory is not None else None
    dispatcher = CommandDispatcher(
        world,
        actor_id=actor_id,
        grids=grids,
        on_terminal_input=(lambda action: bool(terminal.handle_input(action))) if terminal is not None else None,
    )
    for command in commands:
        dispatcher.dispatch(command)
    return build_snapshot(world, seq=len(commands))
