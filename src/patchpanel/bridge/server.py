from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import inspect
import secrets
import struct
from collections.abc import Awaitable, Callable
from time import monotonic
from urllib.parse import parse_qs, urlsplit

from msgspec import ValidationError

from patchpanel.bridge.schema import Command, ServerMessage
from patchpanel.bridge.validation import MAX_MESSAGE_BYTES, CommandIntake, encode_message

LOOPBACK_HOST = "127.0.0.1"
MAX_HANDSHAKE_BYTES = 8 * 1024
WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"

_OPCODE_CONTINUATION = 0x0
_OPCODE_TEXT = 0x1
_OPCODE_BINARY = 0x2
_OPCODE_CLOSE = 0x8
_OPCODE_PING = 0x9
_OPCODE_PONG = 0xA

_HTTP_REASONS = {
    400: "Bad Request",
    401: "Unauthorized",
    403: "Forbidden",
    405: "Method Not Allowed",
    408: "Request Timeout",
    431: "Request Header Fields Too Large",
}


class _ProtocolError(Exception):
    def __init__(self, code: int, reason: str) -> None:
        super().__init__(reason)
        self.code = code
        self.reason = reason


async def _send_http_error(writer: asyncio.StreamWriter, status: int) -> None:
    reason = _HTTP_REASONS.get(status, "Error")
    response = f"HTTP/1.1 {status} {reason}\r\nConnection: close\r\nContent-Length: 0\r\n\r\n"
    writer.write(response.encode("ascii"))
    try:
        await writer.drain()
    except OSError:
        pass


def _is_valid_websocket_key(key: str | None) -> bool:
    if not key:
        return False
    try:
        return len(base64.b64decode(key.encode("ascii"), validate=True)) == 16
    except (ValueError, UnicodeEncodeError):
        return False


def _accept_key(key: str) -> str:
    digest = hashlib.sha1((key + WS_GUID).encode("ascii")).digest()
    return base64.b64encode(digest).decode("ascii")


def _encode_frame(opcode: int, payload: bytes) -> bytes:
    header0 = 0x80 | (opcode & 0x0F)
    length = len(payload)
    if length < 126:
        header = bytes((header0, length))
    elif length < 65536:
        header = struct.pack("!BBH", header0, 126, length)
    else:
        header = struct.pack("!BBQ", header0, 127, length)
    return header + payload


def _encode_close_payload(code: int, reason: str) -> bytes:
    encoded_reason = reason.encode("utf-8")[:123]
    return struct.pack("!H", code) + encoded_reason


def _unmask(payload: bytes, mask: bytes) -> bytes:
    return bytes(byte ^ mask[index & 3] for index, byte in enumerate(payload))


class BridgeConnection:
    """Single authenticated WebSocket connection on the bridge."""

    def __init__(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self._reader = reader
        self._writer = writer
        self._write_lock = asyncio.Lock()
        self._closed = False
        self._close_sent = False

    @property
    def closed(self) -> bool:
        return self._closed

    async def send_message(self, message: ServerMessage) -> None:
        """Encode and send a versioned bridge server message as a text frame."""
        await self._send_frame(_OPCODE_TEXT, encode_message(message))

    async def close(self, code: int = 1000, reason: str = "", *, send_frame: bool = True) -> None:
        """Send a close frame if open and shut down the underlying stream."""
        if send_frame and not self._close_sent and not self._writer.is_closing():
            try:
                await self._send_frame(_OPCODE_CLOSE, _encode_close_payload(code, reason), allow_closed=True)
            except OSError:
                pass
            self._close_sent = True
        self._closed = True
        if not self._writer.is_closing():
            self._writer.close()
        try:
            await self._writer.wait_closed()
        except OSError:
            pass

    async def recv_payload(self) -> bytes | None:
        """Read the next complete data message payload, handling control frames."""
        fragments: list[bytes] | None = None
        fragment_opcode: int | None = None
        fragment_bytes = 0

        while not self._closed:
            fin, opcode, payload = await self._read_frame()
            if opcode == _OPCODE_CLOSE:
                close_code = struct.unpack("!H", payload[:2])[0] if len(payload) >= 2 else 1000
                await self.close(close_code)
                return None
            if opcode == _OPCODE_PING:
                await self._send_frame(_OPCODE_PONG, payload)
                continue
            if opcode == _OPCODE_PONG:
                continue

            if opcode in (_OPCODE_TEXT, _OPCODE_BINARY):
                if fragments is not None:
                    raise _ProtocolError(1002, "Unexpected data frame")
                if fin:
                    if opcode == _OPCODE_TEXT:
                        self._validate_utf8(payload)
                    return payload
                fragments = [payload]
                fragment_opcode = opcode
                fragment_bytes = len(payload)
                continue

            if opcode == _OPCODE_CONTINUATION:
                if fragments is None:
                    raise _ProtocolError(1002, "Unexpected continuation frame")
                fragment_bytes += len(payload)
                if fragment_bytes > MAX_MESSAGE_BYTES:
                    raise _ProtocolError(1009, "Message too big")
                fragments.append(payload)
                if fin:
                    combined = b"".join(fragments)
                    if fragment_opcode == _OPCODE_TEXT:
                        self._validate_utf8(combined)
                    return combined
                continue

            raise _ProtocolError(1002, f"Unsupported opcode {opcode}")
        return None

    @staticmethod
    def _validate_utf8(payload: bytes) -> None:
        try:
            payload.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise _ProtocolError(1007, "Invalid UTF-8") from exc

    async def _send_frame(self, opcode: int, payload: bytes, *, allow_closed: bool = False) -> None:
        if opcode in (_OPCODE_TEXT, _OPCODE_BINARY) and len(payload) > MAX_MESSAGE_BYTES:
            raise ValueError(f"Bridge message exceeds {MAX_MESSAGE_BYTES} bytes")
        async with self._write_lock:
            if (self._closed and not allow_closed) or self._writer.is_closing():
                raise ConnectionError("WebSocket connection is closed")
            self._writer.write(_encode_frame(opcode, payload))
            await self._writer.drain()
            if opcode == _OPCODE_CLOSE:
                self._close_sent = True

    async def _read_frame(self) -> tuple[bool, int, bytes]:
        b0, b1 = await self._reader.readexactly(2)
        if b0 & 0x70:
            raise _ProtocolError(1002, "Unsupported RSV bits")
        fin = bool(b0 & 0x80)
        opcode = b0 & 0x0F
        if not (b1 & 0x80):
            raise _ProtocolError(1002, "Client frames must be masked")

        length = b1 & 0x7F
        if length == 126:
            (length,) = struct.unpack("!H", await self._reader.readexactly(2))
        elif length == 127:
            (length,) = struct.unpack("!Q", await self._reader.readexactly(8))

        is_control = opcode >= 0x8
        if is_control and (not fin or length > 125):
            raise _ProtocolError(1002, "Invalid control frame")
        if not is_control and length > MAX_MESSAGE_BYTES:
            raise _ProtocolError(1009, "Message too big")

        mask = await self._reader.readexactly(4)
        payload = await self._reader.readexactly(length) if length else b""
        return fin, opcode, _unmask(payload, mask)


class BridgeServer:
    """Loopback-only WebSocket server gated by a one-time handshake token."""

    def __init__(
        self,
        *,
        host: str = LOOPBACK_HOST,
        port: int = 0,
        token: str | None = None,
        on_command: Callable[[Command], Awaitable[None] | None] | None = None,
        on_connect: Callable[[BridgeConnection], Awaitable[None] | None] | None = None,
        clock: Callable[[], float] = monotonic,
        handshake_timeout: float = 5.0,
    ) -> None:
        if host != LOOPBACK_HOST:
            raise ValueError(f"BridgeServer must bind only to {LOOPBACK_HOST}")
        if not 0 <= port <= 65535:
            raise ValueError(f"Invalid port: {port}")
        if token is not None and not token:
            raise ValueError("Handshake token must not be empty")
        if handshake_timeout <= 0:
            raise ValueError("Handshake timeout must be positive")

        self._host = host
        self._requested_port = port
        self._bound_port: int | None = None
        self._token = token if token is not None else secrets.token_urlsafe(32)
        self._token_used = False
        self._on_command = on_command
        self._on_connect = on_connect
        self._clock = clock
        self._handshake_timeout = handshake_timeout
        self._server: asyncio.Server | None = None
        self._client: BridgeConnection | None = None
        self._tasks: set[asyncio.Task[None]] = set()
        self._writers: set[asyncio.StreamWriter] = set()

    @property
    def host(self) -> str:
        return self._host

    @property
    def port(self) -> int:
        if self._bound_port is None:
            raise RuntimeError("BridgeServer is not running")
        return self._bound_port

    @property
    def url(self) -> str:
        return f"ws://{self._host}:{self.port}"

    @property
    def connect_url(self) -> str:
        return f"{self.url}/?token={self._token}"

    @property
    def token(self) -> str:
        return self._token

    @property
    def token_consumed(self) -> bool:
        return self._token_used

    def rotate_token(self, token: str | None = None) -> str:
        """Issue a fresh one-time handshake token for a reconnect."""
        if token is not None and not token:
            raise ValueError("Handshake token must not be empty")
        self._token = token if token is not None else secrets.token_urlsafe(32)
        self._token_used = False
        return self._token

    @property
    def client(self) -> BridgeConnection | None:
        if self._client is not None and self._client.closed:
            return None
        return self._client

    async def start(self) -> None:
        if self._server is not None:
            return
        self._server = await asyncio.start_server(self._accept_client, host=self._host, port=self._requested_port)
        self._bound_port = self._server.sockets[0].getsockname()[1]

    async def close(self) -> None:
        if self._client is not None:
            await self._client.close(1001, "Server shutting down")
            self._client = None
        for writer in tuple(self._writers):
            if not writer.is_closing():
                writer.close()
        for task in tuple(self._tasks):
            task.cancel()
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        if self._server is not None:
            self._server.close()
            await self._server.wait_closed()
            self._server = None
        self._bound_port = None

    async def send(self, message: ServerMessage) -> None:
        client = self.client
        if client is None:
            raise ConnectionError("No bridge client connected")
        await client.send_message(message)

    async def __aenter__(self) -> BridgeServer:
        await self.start()
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.close()

    async def _accept_client(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        task = asyncio.current_task()
        if task is not None:
            self._tasks.add(task)
        self._writers.add(writer)
        connection: BridgeConnection | None = None
        try:
            connection = await self._handshake(reader, writer)
            if connection is None:
                return
            self._client = connection
            if self._on_connect is not None:
                result = self._on_connect(connection)
                if inspect.isawaitable(result):
                    await result
            await self._serve_connection(connection)
        except asyncio.CancelledError:
            if connection is not None:
                await connection.close(1001, "Server shutting down")
            raise
        finally:
            if connection is not None and self._client is connection:
                self._client = None
            self._writers.discard(writer)
            if task is not None:
                self._tasks.discard(task)
            if not writer.is_closing():
                writer.close()
            try:
                await writer.wait_closed()
            except OSError:
                pass

    async def _handshake(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> BridgeConnection | None:
        lines = await self._read_http_lines(reader, writer)
        if lines is None:
            return None

        parsed_request = self._parse_http_request(lines)
        if isinstance(parsed_request, int):
            await _send_http_error(writer, parsed_request)
            return None
        target, headers = parsed_request

        if not self._valid_upgrade_headers(headers):
            await _send_http_error(writer, 400)
            return None

        if not self._consume_token(target, headers):
            await _send_http_error(writer, 401)
            return None

        accept = _accept_key(headers["sec-websocket-key"])
        response = (
            "HTTP/1.1 101 Switching Protocols\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Accept: {accept}\r\n"
            "\r\n"
        )
        writer.write(response.encode("ascii"))
        await writer.drain()
        return BridgeConnection(reader, writer)

    async def _read_http_lines(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> list[bytes] | None:
        lines: list[bytes] = []
        total = 0
        try:
            async with asyncio.timeout(self._handshake_timeout):
                while True:
                    line = await reader.readline()
                    if not line:
                        return None
                    total += len(line)
                    if total > MAX_HANDSHAKE_BYTES:
                        await _send_http_error(writer, 431)
                        return None
                    if not line.endswith(b"\r\n"):
                        await _send_http_error(writer, 400)
                        return None
                    if line == b"\r\n":
                        return lines if lines else None
                    lines.append(line[:-2])
        except TimeoutError:
            await _send_http_error(writer, 408)
            return None
        except (ValueError, asyncio.LimitOverrunError):
            await _send_http_error(writer, 431)
            return None
        except OSError:
            return None

    def _parse_http_request(self, lines: list[bytes]) -> tuple[str, dict[str, str]] | int:
        try:
            request_line = lines[0].decode("ascii")
        except UnicodeDecodeError:
            return 400
        parts = request_line.split(" ")
        if len(parts) != 3:
            return 400
        method, target, version = parts
        if method != "GET":
            return 405
        if version != "HTTP/1.1":
            return 400

        headers: dict[str, str] = {}
        for raw in lines[1:]:
            try:
                decoded = raw.decode("latin-1")
            except UnicodeDecodeError:
                return 400
            if ":" not in decoded:
                return 400
            name, value = decoded.split(":", 1)
            key = name.strip().lower()
            val = value.strip()
            if not key:
                return 400
            if key == "connection" and key in headers:
                headers[key] = f"{headers[key]}, {val}"
            elif key in headers:
                return 400
            else:
                headers[key] = val

        host_header = headers.get("host")
        if not host_header:
            return 400
        if urlsplit(f"//{host_header}").hostname not in {"127.0.0.1", "localhost"}:
            return 403
        origin = headers.get("origin")
        if origin is not None and urlsplit(origin).hostname not in {"127.0.0.1", "localhost"}:
            return 403
        return target, headers

    @staticmethod
    def _valid_upgrade_headers(headers: dict[str, str]) -> bool:
        if headers.get("upgrade", "").lower() != "websocket":
            return False
        connection_tokens = {token.strip().lower() for token in headers.get("connection", "").split(",")}
        if "upgrade" not in connection_tokens:
            return False
        if headers.get("sec-websocket-version") != "13":
            return False
        return _is_valid_websocket_key(headers.get("sec-websocket-key"))

    def _consume_token(self, target: str, headers: dict[str, str]) -> bool:
        params = parse_qs(urlsplit(target).query, keep_blank_values=True)
        query_tokens = params.get("token")
        if query_tokens is not None and len(query_tokens) != 1:
            return False
        query_token = query_tokens[0] if query_tokens is not None else None

        bearer_token: str | None = None
        if "authorization" in headers:
            scheme, sep, credentials = headers["authorization"].partition(" ")
            if scheme.lower() != "bearer" or not sep or not credentials.strip():
                return False
            bearer_token = credentials.strip()

        if query_token is not None and bearer_token is not None:
            if not hmac.compare_digest(query_token, bearer_token):
                return False

        presented = query_token if query_token is not None else bearer_token
        if presented is None:
            return False

        matched = hmac.compare_digest(presented, self._token)
        if self._token_used or not matched:
            return False
        self._token_used = True
        return True

    async def _serve_connection(self, connection: BridgeConnection) -> None:
        intake = CommandIntake(clock=self._clock)
        try:
            while not connection.closed:
                payload = await connection.recv_payload()
                if payload is None:
                    break
                try:
                    command = intake.decode(payload)
                except ValueError as exc:
                    code = 1009 if "exceeds" in str(exc) else 1008
                    await connection.close(code, str(exc))
                    break
                except ValidationError as exc:
                    await connection.close(1008, str(exc))
                    break
                if self._on_command is not None:
                    result = self._on_command(command)
                    if inspect.isawaitable(result):
                        await result
        except _ProtocolError as exc:
            await connection.close(exc.code, exc.reason)
        except (asyncio.IncompleteReadError, ConnectionError, OSError):
            await connection.close(send_frame=False)
