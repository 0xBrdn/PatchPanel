from __future__ import annotations

import ipaddress
from pathlib import Path
from typing import Any

MAX_MESSAGE_BYTES = 64 * 1024
ALLOWED_LOOPBACK = {"127.0.0.1", "::1"}


class BridgeSecurityError(ValueError):
    """Raised when a bridge message or path violates security policy."""


def assert_loopback_host(host: str) -> None:
    if host in ALLOWED_LOOPBACK:
        return
    try:
        ip = ipaddress.ip_address(host)
    except ValueError as error:
        raise BridgeSecurityError(f"invalid host: {host}") from error
    if not ip.is_loopback:
        raise BridgeSecurityError("bridge must bind to loopback only")


def assert_message_size(payload: bytes | str) -> None:
    size = len(payload.encode("utf-8")) if isinstance(payload, str) else len(payload)
    if size > MAX_MESSAGE_BYTES:
        raise BridgeSecurityError(f"message exceeds {MAX_MESSAGE_BYTES} bytes")


def assert_known_fields(data: dict[str, Any], allowed: set[str]) -> None:
    unknown = set(data) - allowed
    if unknown:
        raise BridgeSecurityError(f"unknown fields: {sorted(unknown)}")


def assert_one_time_token(provided: str, expected: str, *, consumed: bool) -> None:
    if consumed:
        raise BridgeSecurityError("token already consumed")
    if not expected or provided != expected:
        raise BridgeSecurityError("invalid token")


def resolve_safe_path(root: Path, user_path: str) -> Path:
    if not user_path or user_path.startswith("/") or user_path.startswith("\\"):
        raise BridgeSecurityError("absolute paths are forbidden")
    if ".." in Path(user_path).parts:
        raise BridgeSecurityError("path traversal is forbidden")
    target = (root / user_path).resolve()
    root_resolved = root.resolve()
    if not str(target).startswith(str(root_resolved)):
        raise BridgeSecurityError("path escapes bridge root")
    return target
