import asyncio
import base64
import os
import random
import struct

import msgspec
import pytest

from patchpanel.bridge.server import BridgeServer
from patchpanel.bridge.validation import MAX_MESSAGE_BYTES, CommandIntake, decode_server_message


@pytest.mark.parametrize("seed", [0, 1, 2, 3, 4])
def test_fuzz_malformed_command_and_server_payloads_never_crash(seed: int) -> None:
    rng = random.Random(seed)
    intake = CommandIntake(clock=lambda: 0.0)
    samples = [
        b"",
        b"{}",
        b"[]",
        b"null",
        b"\xff\xfe\xfd",
        b'{"type":"command"}',
        b'{"type":"command","schema_version":1,"seq":0,"action":{"type":"unknown"}}',
        b'{"type":"snapshot","schema_version":1,"seq":0,"entities":[]}',
        b'{"type":"command","schema_version":1,"seq":0,"action":{"type":"interact","target_id":123}}',
        b"{" * 256,
        b"x" * (MAX_MESSAGE_BYTES + 1),
    ]
    for _ in range(40):
        length = rng.randint(0, 512)
        samples.append(bytes(rng.getrandbits(8) for _ in range(length)))

    for payload in samples:
        with pytest.raises((ValueError, msgspec.ValidationError, msgspec.DecodeError)):
            intake.decode(payload)
        if not payload.startswith(b'{"type":"snapshot"'):
            with pytest.raises((ValueError, msgspec.ValidationError, msgspec.DecodeError)):
                decode_server_message(payload)


def test_fuzz_malformed_websocket_frames_and_handshakes() -> None:
    async def scenario() -> None:
        async with BridgeServer(token="fuzz-tok") as server:
            # 1. Garbage HTTP handshake bytes -> server closes cleanly without crashing.
            for garbage in (b"NOT_HTTP\r\n\r\n", b"GET / HTTP/1.0\r\n\r\n", b"\x00\xff\xfe\r\n\r\n"):
                reader, writer = await asyncio.open_connection("127.0.0.1", server.port)
                writer.write(garbage)
                await writer.drain()
                resp = await reader.read(1024)
                assert resp.startswith(b"HTTP/1.1 4") or resp == b""
                writer.close()
                await writer.wait_closed()

            # 2. Malformed WebSocket frames after valid handshake -> protocol close (1002/1007/1008).
            malformed_frames = [
                bytes((0x91, 0x80)) + os.urandom(4),  # RSV1 set
                bytes((0x83, 0x80)) + os.urandom(4),  # Unknown opcode 0x3
                bytes((0x09, 0x80)) + os.urandom(4),  # Fragmented control frame (FIN=0, ping)
                bytes((0x80, 0x80)) + os.urandom(4),  # Unexpected continuation frame
            ]
            for frame in malformed_frames:
                server.rotate_token("fuzz-tok")
                reader, writer = await asyncio.open_connection("127.0.0.1", server.port)
                key = base64.b64encode(os.urandom(16)).decode("ascii")
                writer.write(
                    (
                        f"GET /?token=fuzz-tok HTTP/1.1\r\n"
                        f"Host: 127.0.0.1:{server.port}\r\n"
                        "Upgrade: websocket\r\n"
                        "Connection: Upgrade\r\n"
                        f"Sec-WebSocket-Key: {key}\r\n"
                        "Sec-WebSocket-Version: 13\r\n\r\n"
                    ).encode("ascii")
                )
                await writer.drain()
                await reader.readuntil(b"\r\n\r\n")

                writer.write(frame)
                await writer.drain()
                b0, b1 = await reader.readexactly(2)
                assert (b0 & 0x0F) == 0x8
                length = b1 & 0x7F
                payload = await reader.readexactly(length)
                assert struct.unpack("!H", payload[:2])[0] == 1002
                writer.close()
                await writer.wait_closed()

    asyncio.run(scenario())
