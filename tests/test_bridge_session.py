import asyncio
import base64
import os
import struct

from patchpanel.bridge.schema import Command, Diff, Event as BridgeEvent, MoveIntent, Snapshot, TerminalInput
from patchpanel.bridge.session import BridgeSession, LaunchInfo
from patchpanel.bridge.validation import decode_server_message, encode_message
from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.cli.linux.state import ShellState
from patchpanel.core.actor import Actor
from patchpanel.core.topology import World
from patchpanel.core.world import PhysicalDevice, Room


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


async def _connect(port: int, token: str) -> tuple[asyncio.StreamReader, asyncio.StreamWriter, int]:
    reader, writer = await asyncio.open_connection("127.0.0.1", port)
    key = base64.b64encode(os.urandom(16)).decode("ascii")
    req = (
        f"GET /?token={token} HTTP/1.1\r\n"
        f"Host: 127.0.0.1:{port}\r\n"
        "Upgrade: websocket\r\n"
        "Connection: Upgrade\r\n"
        f"Sec-WebSocket-Key: {key}\r\n"
        "Sec-WebSocket-Version: 13\r\n\r\n"
    )
    writer.write(req.encode("ascii"))
    await writer.drain()
    raw = await reader.readuntil(b"\r\n\r\n")
    status = int(raw.split(b"\r\n", 1)[0].split(b" ")[1])
    return reader, writer, status


def test_session_lifecycle_hooks_and_reconnect_with_fresh_snapshot() -> None:
    world = World(
        rooms=[Room("office", "Office")],
        devices=[PhysicalDevice("pc1", "workstation", "office")],
        actors=[Actor("player", "office", (0, 0))],
    )
    launched: list[LaunchInfo] = []
    shutdowns: list[str] = []

    async def scenario() -> None:
        session = BridgeSession(
            world,
            token="tok-1",
            on_launch=launched.append,
            on_shutdown=lambda: shutdowns.append("closed"),
        )
        session.terminal.register_linux("pc1", LinuxShell(ShellState("operator", "pc1")))

        async with session:
            assert len(launched) == 1
            assert launched[0].url == f"ws://127.0.0.1:{session.server.port}"
            assert launched[0].token == "tok-1"

            r1, w1, s1 = await _connect(session.server.port, "tok-1")
            assert s1 == 101

            op, payload = await _read_frame(r1)
            assert op == 0x1
            snap1 = decode_server_message(payload)
            assert isinstance(snap1, Snapshot)
            assert snap1.seq == 0

            # Send MoveIntent + TerminalInput over the bridge.
            w1.write(_mask_frame(0x1, encode_message(Command(1, 0, MoveIntent((1.0, 0.0))))))
            w1.write(_mask_frame(0x1, encode_message(Command(1, 1, TerminalInput("pc1", "whoami")))))
            await w1.drain()

            op, out_payload = await _read_frame(r1)
            assert op == 0x1
            term_evt = decode_server_message(out_payload)
            assert isinstance(term_evt, BridgeEvent)
            assert term_evt.name == "TerminalOutput"
            assert term_evt.fields["output"] == "operator\n"
            assert world.actors[0].position == (1, 0)

            assert await session.tick_diff(force=True) is True
            op, diff_payload = await _read_frame(r1)
            assert op == 0x1
            diff = decode_server_message(diff_payload)
            assert isinstance(diff, Diff)
            assert [(e.kind, e.id) for e in diff.changed] == [("actor", "player")]

            # Disconnect first client.
            w1.write(_mask_frame(0x8, struct.pack("!H", 1000)))
            await w1.drain()
            await _read_frame(r1)
            w1.close()
            await w1.wait_closed()

            # Old token cannot be reused; issue reconnect token and get fresh snapshot.
            _, w_old, s_old = await _connect(session.server.port, "tok-1")
            w_old.close()
            await w_old.wait_closed()
            assert s_old == 401

            info2 = session.issue_reconnect_token("tok-2")
            assert info2.token == "tok-2"

            r2, w2, s2 = await _connect(session.server.port, "tok-2")
            assert s2 == 101
            op, snap2_payload = await _read_frame(r2)
            assert op == 0x1
            snap2 = decode_server_message(snap2_payload)
            assert isinstance(snap2, Snapshot)
            assert snap2.seq > diff.seq
            actor_entity = next(e for e in snap2.entities if e.kind == "actor" and e.id == "player")
            assert actor_entity.fields["position"] == [1, 0]

            # Graceful shutdown sends close 1001 to connected client and runs on_shutdown.
            await session.close()
            op, close_payload = await _read_frame(r2)
            assert op == 0x8
            assert struct.unpack("!H", close_payload[:2])[0] == 1001
            w2.close()
            await w2.wait_closed()

        assert shutdowns == ["closed"]

    asyncio.run(scenario())
