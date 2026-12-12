import asyncio
import base64
import os
import struct

from patchpanel.bridge.replay import apply_diff, decode_command_log_strict, encode_command_log, replay_commands
from patchpanel.bridge.schema import (
    Command, Diff, Interact, MoveIntent, OpenDevice, Plug, PortRef as BridgePortRef, Snapshot,
    TerminalInput, Unplug,
)
from patchpanel.bridge.session import BridgeSession
from patchpanel.bridge.terminal import TerminalChannel
from patchpanel.bridge.validation import decode_server_message, encode_message
from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.cli.linux.state import ShellState
from patchpanel.core.actor import Actor, Badge
from patchpanel.core.cabling import EthernetCable
from patchpanel.core.spatial.grid import Surface, Tile, TileGrid
from patchpanel.core.spatial.noise import MovementMode
from patchpanel.core.topology import World
from patchpanel.core.world import Door, NetworkInterface, PhysicalDevice, Room, WallJack


def _make_world() -> World:
    return World(
        rooms=[Room("office", "Office"), Room("server_room", "Server Room")],
        doors=[Door("d1", "office", "server_room", locked=True, required_badge_level=1)],
        wall_jacks=[WallJack("jack1", "office")],
        devices=[
            PhysicalDevice("sw1", "switch", "server_room", interfaces=[NetworkInterface("Gi0/1", 1000)]),
            PhysicalDevice("pc1", "workstation", "office", interfaces=[NetworkInterface("eth0", 1000)]),
        ],
        actors=[Actor("player", "office", (0, 0), inventory=[Badge("b1", 1)])],
        cables=[EthernetCable("c1")],
    )


def _make_grids() -> dict[str, TileGrid]:
    tile = Tile(Surface.TILE)
    grid = TileGrid(((tile, tile, tile), (tile, tile, tile), (tile, tile, tile)))
    return {"office": grid, "server_room": grid}


def _make_terminal(world: World) -> TerminalChannel:
    channel = TerminalChannel()
    channel.register_linux("pc1", LinuxShell(ShellState("operator", "pc1")))
    return channel


def _mask_frame(opcode: int, payload: bytes) -> bytes:
    header = bytes((0x80 | opcode, 0x80 | len(payload))) if len(payload) < 126 else struct.pack(
        "!BBH", 0x80 | opcode, 0x80 | 126, len(payload)
    )
    mask = os.urandom(4)
    return header + mask + bytes(b ^ mask[i & 3] for i, b in enumerate(payload))


async def _read_frame(reader: asyncio.StreamReader) -> tuple[int, bytes]:
    b0, b1 = await reader.readexactly(2)
    length = b1 & 0x7F
    if length == 126:
        (length,) = struct.unpack("!H", await reader.readexactly(2))
    elif length == 127:
        (length,) = struct.unpack("!Q", await reader.readexactly(8))
    payload = await reader.readexactly(length) if length else b""
    return b0 & 0x0F, payload


def test_offline_log_is_not_throttled_as_one_live_frame() -> None:
    commands = tuple(Command(1, seq, OpenDevice("pc1")) for seq in range(32))
    encoded = encode_command_log(commands)
    assert decode_command_log_strict(b"\n" + encoded + b"\n\n") == commands


def test_command_log_replay_produces_identical_snapshots() -> None:
    commands = (
        Command(1, 0, MoveIntent((1.0, 0.0), MovementMode.SNEAK)),
        Command(1, 1, Plug("c1", BridgePortRef("jack1"))),
        Command(1, 2, OpenDevice("pc1")),
        Command(1, 3, TerminalInput("pc1", "pwd")),
        Command(1, 4, Interact("d1")),
        Command(1, 5, Unplug("c1", BridgePortRef("jack1"))),
    )
    encoded = encode_command_log(commands)
    assert decode_command_log_strict(encoded) == commands

    grids = _make_grids()
    snap_a = replay_commands(_make_world, commands, grids=grids, terminal_factory=_make_terminal)
    snap_b = replay_commands(_make_world, encoded, grids=grids, terminal_factory=_make_terminal)
    assert snap_a == snap_b


def test_live_bridge_session_matches_offline_replay_snapshot() -> None:
    commands = (
        Command(1, 0, MoveIntent((1.0, 0.0), MovementMode.WALK)),
        Command(1, 1, Plug("c1", BridgePortRef("jack1"))),
        Command(1, 2, Interact("d1")),
        Command(1, 3, MoveIntent((0.0, 1.0), MovementMode.RUN)),
    )
    grids = _make_grids()
    offline_snap = replay_commands(_make_world, commands, grids=grids)

    async def scenario() -> Snapshot:
        world = _make_world()
        async with BridgeSession(world, token="replay-tok", grids=grids) as session:
            reader, writer = await asyncio.open_connection("127.0.0.1", session.server.port)
            key = base64.b64encode(os.urandom(16)).decode("ascii")
            writer.write(
                (
                    f"GET /?token=replay-tok HTTP/1.1\r\n"
                    f"Host: 127.0.0.1:{session.server.port}\r\n"
                    "Upgrade: websocket\r\n"
                    "Connection: Upgrade\r\n"
                    f"Sec-WebSocket-Key: {key}\r\n"
                    "Sec-WebSocket-Version: 13\r\n\r\n"
                ).encode("ascii")
            )
            await writer.drain()
            await reader.readuntil(b"\r\n\r\n")

            _, snap_payload = await _read_frame(reader)
            client_snap = decode_server_message(snap_payload)
            assert isinstance(client_snap, Snapshot)

            for cmd in commands:
                writer.write(_mask_frame(0x1, encode_message(cmd)))
            await writer.drain()

            # Wait briefly for commands to apply, then tick a diff and apply it client-side.
            for _ in range(20):
                await asyncio.sleep(0.01)
                if world.actors[0].position == (1, 1):
                    break

            assert await session.tick_diff(force=True) is True
            while True:
                _, payload = await _read_frame(reader)
                msg = decode_server_message(payload)
                if isinstance(msg, Diff):
                    client_snap = apply_diff(client_snap, msg)
                    break

            writer.close()
            await writer.wait_closed()
            return client_snap

    live_snap = asyncio.run(scenario())
    live_by_key = {(e.kind, e.id): e.fields for e in live_snap.entities}
    offline_by_key = {(e.kind, e.id): e.fields for e in offline_snap.entities}
    assert live_by_key == offline_by_key
