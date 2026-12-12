from collections import deque
from collections.abc import Callable
from time import monotonic

import msgspec

from patchpanel.bridge.schema import (
    BridgeMessage, Command, GameAction, Interact, MoveIntent, OpenDevice, Plug, ServerMessage, TerminalComplete, TerminalHelp, TerminalInput, Unplug,
)

MAX_MESSAGE_BYTES = 64 * 1024
COMMANDS_PER_SECOND = {
    MoveIntent: 60, Interact: 10, Plug: 10, Unplug: 10, OpenDevice: 10, TerminalInput: 30, TerminalComplete: 15, TerminalHelp: 15, GameAction: 10,
}

_command_decoder = msgspec.json.Decoder(Command)
_server_decoder = msgspec.json.Decoder(ServerMessage)


def _check_size(data: bytes) -> bytes:
    if len(data) > MAX_MESSAGE_BYTES:
        raise ValueError(f"Bridge message exceeds {MAX_MESSAGE_BYTES} bytes")
    return data


def encode_message(message: BridgeMessage) -> bytes:
    return _check_size(msgspec.json.encode(message))


def decode_server_message(data: bytes) -> ServerMessage:
    return _server_decoder.decode(_check_size(data))


class CommandIntake:
    """Track accepted commands for one client over a rolling second."""

    def __init__(self, clock: Callable[[], float] = monotonic) -> None:
        self._clock = clock
        self._accepted: dict[type, deque[float]] = {}

    def decode(self, data: bytes) -> Command:
        command = _command_decoder.decode(_check_size(data))
        kind = type(command.action)
        now = self._clock()
        recent = self._accepted.setdefault(kind, deque())
        while recent and recent[0] <= now - 1.0:
            recent.popleft()
        if len(recent) >= COMMANDS_PER_SECOND[kind]:
            raise ValueError(f"Rate limit exceeded for {kind.__struct_config__.tag}")
        recent.append(now)
        return command
