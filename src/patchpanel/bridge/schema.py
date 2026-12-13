from typing import Annotated, Literal

import msgspec

from patchpanel.core.spatial.noise import MovementMode

type EntityKind = Literal["room", "door", "device", "port", "cable", "actor", "mission", "telemetry", "camera"]
type SequenceNumber = Annotated[int, msgspec.Meta(ge=0)]


class EntityRef(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    kind: EntityKind
    id: str


class Entity(EntityRef):
    fields: dict[str, object]


class Envelope(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    schema_version: Literal[1]
    seq: SequenceNumber


class Snapshot(Envelope, tag="snapshot"):
    entities: tuple[Entity, ...]


class Diff(Envelope, tag="diff"):
    changed: tuple[Entity, ...]
    removed: tuple[EntityRef, ...]


class Event(Envelope, tag="event"):
    name: str
    fields: dict[str, object]


class MoveIntent(msgspec.Struct, frozen=True, forbid_unknown_fields=True, tag="move_intent"):
    direction: tuple[float, float]
    mode: MovementMode = MovementMode.WALK


class Interact(msgspec.Struct, frozen=True, forbid_unknown_fields=True, tag="interact"):
    target_id: str


class PortRef(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    owner_id: str
    port_id: str | None = None


class Plug(msgspec.Struct, frozen=True, forbid_unknown_fields=True, tag="plug"):
    cable_id: str
    port: PortRef


class Unplug(msgspec.Struct, frozen=True, forbid_unknown_fields=True, tag="unplug"):
    cable_id: str
    port: PortRef


class OpenDevice(msgspec.Struct, frozen=True, forbid_unknown_fields=True, tag="open_device"):
    device_id: str


class TerminalInput(msgspec.Struct, frozen=True, forbid_unknown_fields=True, tag="terminal_input"):
    device_id: str
    text: str


class TerminalComplete(msgspec.Struct, frozen=True, forbid_unknown_fields=True, tag="terminal_complete"):
    device_id: str
    prefix: str


class TerminalHelp(msgspec.Struct, frozen=True, forbid_unknown_fields=True, tag="terminal_help"):
    device_id: str
    token: str


class GameAction(msgspec.Struct, frozen=True, forbid_unknown_fields=True, tag="game_action"):
    operation: Literal["lock_account", "isolate_host", "use_gadget", "save_sandbox", "take_lift", "select_kit"]
    target_id: str
    domain: str = ""


class Command(Envelope, tag="command"):
    action: MoveIntent | Interact | Plug | Unplug | OpenDevice | TerminalInput | TerminalComplete | TerminalHelp | GameAction


type ServerMessage = Snapshot | Diff | Event
type BridgeMessage = ServerMessage | Command
