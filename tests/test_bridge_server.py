import asyncio
import base64
import hashlib
import os
import struct

import pytest

from patchpanel.bridge.schema import Command, Entity, Interact, MoveIntent, Snapshot
from patchpanel.bridge.server import MAX_HANDSHAKE_BYTES, WS_GUID, BridgeConnection, BridgeServer
from patchpanel.bridge.validation import MAX_MESSAGE_BYTES, decode_server_message, encode_message


def _make_ws_key() -> str:
    return base64.b64encode(os.urandom(16)).decode("ascii")


def _mask_frame(opcode: int, payload: bytes, *, fin: bool = True, masked: bool = True) -> bytes:
    b0 = (0x80 if fin else 0) | opcode
    mask_bit = 0x80 if masked else 0
    length = len(payload)
    if length < 126:
        header = bytes((b0, mask_bit | length))
    elif length < 65536:
        header = struct.pack("!BBH", b0, mask_bit | 126, length)
    else:
        header = struct.pack("!BBQ", b0, mask_bit | 127, length)
    if not masked:
        return header + payload
    mask = os.urandom(4)
    masked_payload = bytes(byte ^ mask[index & 3] for index, byte in enumerate(payload))
    return header + mask + masked_payload


async def _read_http_status(reader: asyncio.StreamReader) -> tuple[int, dict[str, str]]:
    raw = await reader.readuntil(b"\r\n\r\n")
    lines = raw[:-4].split(b"\r\n")
    status = int(lines[0].decode("ascii").split(" ")[1])
    headers: dict[str, str] = {}
    for line in lines[1:]:
        name, value = line.decode("latin-1").split(":", 1)
        headers[name.strip().lower()] = value.strip()
    return status, headers


async def _read_server_frame(reader: asyncio.StreamReader) -> tuple[bool, int, bytes]:
    b0, b1 = await reader.readexactly(2)
    assert not (b1 & 0x80)
    length = b1 & 0x7F
    if length == 126:
        (length,) = struct.unpack("!H", await reader.readexactly(2))
    elif length == 127:
        (length,) = struct.unpack("!Q", await reader.readexactly(8))
    payload = await reader.readexactly(length) if length else b""
    return bool(b0 & 0x80), b0 & 0x0F, payload


async def _open_ws(
    port: int,
    *,
    path: str = "/",
    headers: dict[str, str] | None = None,
    method: str = "GET",
) -> tuple[asyncio.StreamReader, asyncio.StreamWriter, int, dict[str, str]]:
    reader, writer = await asyncio.open_connection("127.0.0.1", port)
    key = _make_ws_key()
    req_headers = {
        "Host": f"127.0.0.1:{port}",
        "Upgrade": "websocket",
        "Connection": "Upgrade",
        "Sec-WebSocket-Key": key,
        "Sec-WebSocket-Version": "13",
    }
    if headers is not None:
        req_headers.update(headers)
    lines = [f"{method} {path} HTTP/1.1"] + [f"{k}: {v}" for k, v in req_headers.items()]
    writer.write(("\r\n".join(lines) + "\r\n\r\n").encode("latin-1"))
    await writer.drain()
    status, resp_headers = await _read_http_status(reader)
    if status == 101 and "sec-websocket-key" in {k.lower() for k in req_headers}:
        used_key = {k.lower(): v for k, v in req_headers.items()}["sec-websocket-key"]
        expected_accept = base64.b64encode(hashlib.sha1((used_key + WS_GUID).encode("ascii")).digest()).decode("ascii")
        assert resp_headers.get("sec-websocket-accept") == expected_accept
    return reader, writer, status, resp_headers


def test_server_enforces_loopback_only_and_validates_config() -> None:
    for bad_host in ("0.0.0.0", "localhost", "::1", "192.168.1.10"):
        with pytest.raises(ValueError, match="127.0.0.1"):
            BridgeServer(host=bad_host)
    with pytest.raises(ValueError, match="empty"):
        BridgeServer(token="")

    async def scenario() -> None:
        async with BridgeServer() as server:
            assert server.host == "127.0.0.1"
            assert server.url == f"ws://127.0.0.1:{server.port}"
            assert server.connect_url == f"ws://127.0.0.1:{server.port}/?token={server.token}"
            assert len(server.token) >= 32
            assert not server.token_consumed
            assert server._server is not None
            sockets = server._server.sockets
            assert len(sockets) == 1
            assert sockets[0].getsockname() == ("127.0.0.1", server.port)

    asyncio.run(scenario())


def test_one_time_token_handshake_and_rejection_of_reuse() -> None:
    async def scenario() -> None:
        connected: list[BridgeConnection] = []
        async with BridgeServer(token="secret-once", on_connect=connected.append) as server:
            # Missing token is rejected without consuming the token.
            _, w1, status1, _ = await _open_ws(server.port, path="/")
            w1.close()
            await w1.wait_closed()
            assert status1 == 401
            assert not server.token_consumed

            # Wrong token is rejected without consuming the token.
            _, w2, status2, _ = await _open_ws(server.port, path="/?token=wrong")
            w2.close()
            await w2.wait_closed()
            assert status2 == 401
            assert not server.token_consumed

            # Mismatched query and Bearer tokens are rejected.
            _, w3, status3, _ = await _open_ws(
                server.port,
                path="/?token=secret-once",
                headers={"Authorization": "Bearer different"},
            )
            w3.close()
            await w3.wait_closed()
            assert status3 == 401
            assert not server.token_consumed

            # Valid token succeeds and consumes the one-time token.
            r_ok, w_ok, status_ok, _ = await _open_ws(server.port, path="/?token=secret-once")
            assert status_ok == 101
            assert server.token_consumed
            assert len(connected) == 1

            # Clean close by client; token remains consumed afterwards.
            w_ok.write(_mask_frame(0x8, struct.pack("!H", 1000)))
            await w_ok.drain()
            _, opcode, close_payload = await _read_server_frame(r_ok)
            assert opcode == 0x8
            assert struct.unpack("!H", close_payload[:2])[0] == 1000
            w_ok.close()
            await w_ok.wait_closed()

            _, w_reuse, status_reuse, _ = await _open_ws(server.port, path="/?token=secret-once")
            w_reuse.close()
            await w_reuse.wait_closed()
            assert status_reuse == 401

    asyncio.run(scenario())


def test_bearer_header_token_and_concurrent_token_race() -> None:
    async def scenario() -> None:
        async with BridgeServer(token="race-token") as server:
            results = await asyncio.gather(*[
                _open_ws(server.port, headers={"Authorization": "Bearer race-token"})
                for _ in range(5)
            ])
            statuses = [status for _, _, status, _ in results]
            assert statuses.count(101) == 1
            assert statuses.count(401) == 4
            for _, writer, _, _ in results:
                writer.close()
                await writer.wait_closed()

    asyncio.run(scenario())


def test_handshake_rejects_bad_headers_methods_and_non_loopback_origin() -> None:
    async def scenario() -> None:
        async with BridgeServer(token="tok") as server:
            # Non-GET method
            _, w, status, _ = await _open_ws(server.port, path="/?token=tok", method="POST")
            w.close()
            await w.wait_closed()
            assert status == 405

            # Non-loopback Host header (DNS rebinding defense)
            _, w, status, _ = await _open_ws(
                server.port, path="/?token=tok", headers={"Host": "evil.example:8765"}
            )
            w.close()
            await w.wait_closed()
            assert status == 403

            # Non-loopback Origin header (CSWSH defense)
            _, w, status, _ = await _open_ws(
                server.port, path="/?token=tok", headers={"Origin": "https://evil.example"}
            )
            w.close()
            await w.wait_closed()
            assert status == 403

            # Invalid Sec-WebSocket-Key
            _, w, status, _ = await _open_ws(
                server.port, path="/?token=tok", headers={"Sec-WebSocket-Key": "not-16-bytes"}
            )
            w.close()
            await w.wait_closed()
            assert status == 400

            # Oversized handshake header
            _, w, status, _ = await _open_ws(
                server.port, path="/?token=tok", headers={"X-Pad": "a" * MAX_HANDSHAKE_BYTES}
            )
            w.close()
            await w.wait_closed()
            assert status == 431
            assert not server.token_consumed

    asyncio.run(scenario())


def test_snapshot_command_exchange_fragmentation_and_ping_pong() -> None:
    async def scenario() -> None:
        received: list[Command] = []
        command_event = asyncio.Event()

        def on_command(cmd: Command) -> None:
            received.append(cmd)
            if len(received) == 2:
                command_event.set()

        snapshot = Snapshot(1, 0, (Entity("room", "office", {"name": "Office"}),))

        async def on_connect(conn: BridgeConnection) -> None:
            await conn.send_message(snapshot)

        async with BridgeServer(token="play", on_connect=on_connect, on_command=on_command) as server:
            reader, writer, status, _ = await _open_ws(server.port, path="/?token=play")
            assert status == 101

            fin, opcode, payload = await _read_server_frame(reader)
            assert fin and opcode == 0x1
            assert decode_server_message(payload) == snapshot

            # Send fragmented command with interleaved Ping frame.
            cmd1 = Command(1, 1, MoveIntent((1.0, 0.0)))
            raw1 = encode_message(cmd1)
            mid = len(raw1) // 2
            writer.write(_mask_frame(0x1, raw1[:mid], fin=False))
            writer.write(_mask_frame(0x9, b"hb"))
            writer.write(_mask_frame(0x0, raw1[mid:], fin=True))
            await writer.drain()

            fin, pong_op, pong_payload = await _read_server_frame(reader)
            assert fin and pong_op == 0xA and pong_payload == b"hb"

            cmd2 = Command(1, 2, Interact("door"))
            writer.write(_mask_frame(0x1, encode_message(cmd2)))
            await writer.drain()

            await asyncio.wait_for(command_event.wait(), timeout=2.0)
            assert received == [cmd1, cmd2]

            event_msg = Snapshot(1, 3, ())
            await server.send(event_msg)
            fin, op2, pay2 = await _read_server_frame(reader)
            assert fin and op2 == 0x1 and decode_server_message(pay2) == event_msg

            writer.close()
            await writer.wait_closed()

        with pytest.raises(ConnectionError, match="No bridge client"):
            await server.send(snapshot)

    asyncio.run(scenario())


def test_frame_and_validation_errors_close_connection() -> None:
    async def scenario() -> None:
        # Unmasked client frame -> 1002 Protocol Error
        async with BridgeServer(token="t1") as server:
            reader, writer, status, _ = await _open_ws(server.port, path="/?token=t1")
            assert status == 101
            writer.write(_mask_frame(0x1, b"{}", masked=False))
            await writer.drain()
            _, opcode, payload = await _read_server_frame(reader)
            assert opcode == 0x8
            assert struct.unpack("!H", payload[:2])[0] == 1002
            writer.close()
            await writer.wait_closed()

        # Oversized frame -> 1009 Message Too Big
        async with BridgeServer(token="t2") as server:
            reader, writer, status, _ = await _open_ws(server.port, path="/?token=t2")
            assert status == 101
            writer.write(_mask_frame(0x1, b"x" * (MAX_MESSAGE_BYTES + 1)))
            await writer.drain()
            _, opcode, payload = await _read_server_frame(reader)
            assert opcode == 0x8
            assert struct.unpack("!H", payload[:2])[0] == 1009
            writer.close()
            await writer.wait_closed()

        # Unknown field in command -> 1008 Policy Violation
        async with BridgeServer(token="t3") as server:
            reader, writer, status, _ = await _open_ws(server.port, path="/?token=t3")
            assert status == 101
            bad_cmd = b'{"type":"command","schema_version":1,"seq":0,"action":{"type":"interact","target_id":"d","extra":1}}'
            writer.write(_mask_frame(0x1, bad_cmd))
            await writer.drain()
            _, opcode, payload = await _read_server_frame(reader)
            assert opcode == 0x8
            assert struct.unpack("!H", payload[:2])[0] == 1008
            writer.close()
            await writer.wait_closed()

        # Per-command rate limit exceeded -> 1008 Policy Violation
        now = 0.0
        async with BridgeServer(token="t4", clock=lambda: now) as server:
            reader, writer, status, _ = await _open_ws(server.port, path="/?token=t4")
            assert status == 101
            for seq in range(11):
                writer.write(_mask_frame(0x1, encode_message(Command(1, seq, Interact("door")))))
            await writer.drain()
            _, opcode, payload = await _read_server_frame(reader)
            assert opcode == 0x8
            assert struct.unpack("!H", payload[:2])[0] == 1008
            writer.close()
            await writer.wait_closed()

    asyncio.run(scenario())
