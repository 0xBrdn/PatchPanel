import asyncio
import base64
import os
import random
import struct

import msgspec
import pytest

from patchpanel.bridge.server import BridgeServer
from patchpanel.bridge.validation import MAX_MESSAGE_BYTES, CommandIntake, decode_server_message


def _mask_frame(opcode: int, payload: bytes, *, fin: bool = True, rsv: int = 0, masked: bool = True) -> bytes:
    b0 = (0x80 if fin else 0) | ((rsv & 0x07) << 4) | (opcode & 0x0F)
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
    return header + mask + bytes(b ^ mask[i & 3] for i, b in enumerate(payload))


def test_fuzz_command_and_server_decoders_never_crash() -> None:
    rng = random.Random(3211)
    intake = CommandIntake(clock=lambda: 0.0)

    corpus = [
        b"",
        b"{",
        b"[]",
        b"null",
        b'"hello"',
        b"\xff\xfe\xfd",
        b'{"type":"command"}',
        b'{"type":"command","schema_version":1,"seq":0,"action":{"type":"unknown"}}',
        b'{"type":"command","schema_version":1,"seq":0,"action":{"type":"move_intent","direction":[NaN,0]}}',
        b'{"type":"command","schema_version":1,"seq":0,"action":{"type":"move_intent","direction":["x",0]}}',
        b'{"type":"command","schema_version":1,"seq":0,"action":{"type":"plug","cable_id":123,"port":{"owner_id":"sw"}}}',
        b'{"type":"snapshot","schema_version":1,"seq":0,"entities":[{"kind":"bogus","id":"1","fields":{}}]}',
        b'{"type":"diff","schema_version":1,"seq":0,"changed":[],"removed":[{"kind":"room"}]}',
        b'{"type":"event","schema_version":1,"seq":0,"name":"X","fields":[],"extra":1}',
        b"{" * 2000 + b"}" * 2000,
        b"x" * (MAX_MESSAGE_BYTES + 1),
    ]

    for _ in range(250):
        size = rng.randint(0, 512)
        corpus.append(rng.randbytes(size))

    valid_json_mutations = [
        {"type": "command", "schema_version": rng.choice([0, 1, 2, "1", None]), "seq": rng.choice([-1, 0, "0", 1.5]),
         "action": rng.choice([None, {}, {"type": "interact"}, {"type": "interact", "target_id": 42}])}
        for _ in range(100)
    ]
    for obj in valid_json_mutations:
        corpus.append(msgspec.json.encode(obj))

    for payload in corpus:
        with pytest.raises((msgspec.ValidationError, ValueError)):
            intake.decode(payload)
        with pytest.raises((msgspec.ValidationError, ValueError)):
            decode_server_message(payload)


def test_fuzz_malformed_handshakes_and_frames_keep_server_healthy() -> None:
    rng = random.Random(3211)

    malformed_handshakes = [
        b"",
        b"GARBAGE\r\n\r\n",
        b"GET /?token=good HTTP/1.0\r\nHost: 127.0.0.1\r\n\r\n",
        b"GET /?token=good HTTP/1.1\r\nHost: 127.0.0.1\r\nHost: 127.0.0.1\r\n\r\n",
        b"GET /?token=good&token=good HTTP/1.1\r\nHost: 127.0.0.1\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Key: AAAAAAAAAAAAAAAAAAAAAA==\r\n\r\n",
        b"GET /?token=good HTTP/1.1\r\nHost: 127.0.0.1\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 12\r\nSec-WebSocket-Key: AAAAAAAAAAAAAAAAAAAAAA==\r\n\r\n",
        b"GET /?token=good HTTP/1.1\r\nHost: 127.0.0.1\r\nAuthorization: Basic abc\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 13\r\nSec-WebSocket-Key: AAAAAAAAAAAAAAAAAAAAAA==\r\n\r\n",
        rng.randbytes(128),
    ]

    bad_frames = [
        _mask_frame(0x1, b"{}", rsv=1),                     # Non-zero RSV
        _mask_frame(0x9, b"ping", fin=False),               # Fragmented control frame
        _mask_frame(0x9, b"x" * 126),                       # Oversized control frame
        _mask_frame(0x0, b"orphan"),                        # Unexpected continuation frame
        _mask_frame(0x1, b"\xff\xfe"),                      # Invalid UTF-8 in text frame
        _mask_frame(0x3, b"reserved-opcode"),               # Unknown opcode
        struct.pack("!BB", 0x81, 0xFF) + struct.pack("!Q", MAX_MESSAGE_BYTES + 10) + b"\x00\x00\x00\x00",
    ]

    async def scenario() -> None:
        async with BridgeServer(token="good", handshake_timeout=0.5) as server:
            for raw in malformed_handshakes:
                reader, writer = await asyncio.open_connection("127.0.0.1", server.port)
                writer.write(raw)
                await writer.drain()
                await asyncio.wait_for(reader.read(1024), timeout=1.0)
                writer.close()
                await writer.wait_closed()
                assert not server.token_consumed

            for frame in bad_frames:
                server.rotate_token("good")
                reader, writer = await asyncio.open_connection("127.0.0.1", server.port)
                key = base64.b64encode(os.urandom(16)).decode("ascii")
                writer.write(
                    (
                        f"GET /?token=good HTTP/1.1\r\n"
                        f"Host: 127.0.0.1:{server.port}\r\n"
                        "Upgrade: websocket\r\n"
                        "Connection: Upgrade\r\n"
                        f"Sec-WebSocket-Key: {key}\r\n"
                        "Sec-WebSocket-Version: 13\r\n\r\n"
                    ).encode("ascii")
                )
                await writer.drain()
                resp = await reader.readuntil(b"\r\n\r\n")
                assert b"101 Switching Protocols" in resp
                writer.write(frame)
                await writer.drain()
                close_bytes = await asyncio.wait_for(reader.read(256), timeout=1.0)
                assert close_bytes  # Server sent close frame before closing
                writer.close()
                await writer.wait_closed()

    asyncio.run(scenario())
