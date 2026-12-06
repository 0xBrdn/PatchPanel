import msgspec
import pytest

from patchpanel.bridge.schema import Command, Event, Interact, TerminalInput
from patchpanel.bridge.validation import MAX_MESSAGE_BYTES, CommandIntake, decode_server_message, encode_message


def test_byte_limit_includes_the_envelope_and_utf8_encoding() -> None:
    def command(text: str) -> Command:
        return Command(1, 0, TerminalInput("sw", text))

    remaining = MAX_MESSAGE_BYTES - len(encode_message(command("")))
    text = "é" * (remaining // 2) + "x" * (remaining % 2)
    raw = encode_message(command(text))
    assert len(raw) == MAX_MESSAGE_BYTES
    assert CommandIntake().decode(raw) == command(text)
    with pytest.raises(ValueError, match="exceeds"):
        encode_message(command(text + "x"))
    for decode in (CommandIntake().decode, decode_server_message):
        with pytest.raises(ValueError, match="exceeds"):
            decode(raw + b" ")


@pytest.mark.parametrize("level", ["envelope", "action", "port"])
def test_unknown_command_fields_are_rejected(level: str) -> None:
    port = {"owner_id": "sw"}
    action = {"type": "plug", "port": port, "cable_id": "lead"}
    envelope = {"type": "command", "schema_version": 1, "seq": 0, "action": action}
    {"envelope": envelope, "action": action, "port": port}[level]["extra"] = True
    with pytest.raises(msgspec.ValidationError, match="extra"):
        CommandIntake().decode(msgspec.json.encode(envelope))


def test_server_envelope_is_strict_but_preserves_event_fields() -> None:
    event = Event(1, 2, "DoorAccessed", {"granted": True})
    assert decode_server_message(encode_message(event)) == event
    with pytest.raises(msgspec.ValidationError, match="extra"):
        decode_server_message(msgspec.json.encode(msgspec.to_builtins(event) | {"extra": True}))


def test_rate_limit_is_per_client_and_action_with_a_rolling_window() -> None:
    now = 0.0
    intake = CommandIntake(lambda: now)
    raw = encode_message(Command(1, 0, Interact("door")))
    intake.decode(raw)
    now = 0.5
    for _ in range(9):
        intake.decode(raw)
    now = 0.999
    with pytest.raises(ValueError, match="Rate limit"):
        intake.decode(raw)
    intake.decode(encode_message(Command(1, 1, TerminalInput("sw", "show vlan"))))
    CommandIntake(lambda: now).decode(raw)
    now = 1.0
    intake.decode(raw)
    with pytest.raises(ValueError, match="Rate limit"):
        intake.decode(raw)
