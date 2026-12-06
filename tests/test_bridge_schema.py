import msgspec
import pytest

from patchpanel.bridge.schema import (
    BridgeMessage, Command, Diff, Entity, EntityRef, Event, Interact, MoveIntent, OpenDevice,
    Plug, ServerMessage, Snapshot, TerminalInput, Unplug,
)
from patchpanel.core.events import PortRef


def test_server_messages_round_trip_with_entity_identity() -> None:
    room = Entity("room", "office", {"name": "Office", "tiles": [[1, 2]]})
    messages = (
        Snapshot(1, 0, (room,)),
        Diff(1, 1, (room,), (EntityRef("actor", "visitor"),)),
        Event(1, 2, "CablePlugged", {"cable_id": "lead"}),
    )
    for tag, message in zip(("snapshot", "diff", "event"), messages, strict=True):
        encoded = msgspec.json.encode(message)
        assert msgspec.json.decode(encoded)["type"] == tag
        assert msgspec.json.decode(encoded, type=ServerMessage) == message
        assert msgspec.json.decode(encoded, type=BridgeMessage) == message


@pytest.mark.parametrize("action", [
    MoveIntent((0.5, -0.5)), Interact("door"), Plug("lead", PortRef("sw", "Gi1")),
    Unplug("lead", PortRef("jack")), OpenDevice("sw"), TerminalInput("sw", "show vlan"),
])
def test_command_round_trip(action: MoveIntent | Interact | Plug | Unplug | OpenDevice | TerminalInput) -> None:
    command = Command(1, 3, action)
    encoded = msgspec.json.encode(command)
    assert msgspec.json.decode(encoded, type=BridgeMessage) == command
    with pytest.raises(msgspec.ValidationError):
        msgspec.json.decode(encoded, type=ServerMessage)


@pytest.mark.parametrize("fields", [
    {"seq": 0}, {"schema_version": 1}, {"schema_version": 2, "seq": 0}, {"schema_version": 1, "seq": -1},
])
def test_envelope_requires_supported_version_and_sequence(fields: dict[str, int]) -> None:
    encoded = msgspec.json.encode({"type": "snapshot", "entities": [], **fields})
    with pytest.raises(msgspec.ValidationError):
        msgspec.json.decode(encoded, type=BridgeMessage)
