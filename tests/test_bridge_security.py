from __future__ import annotations

import pytest

from patchpanel.bridge.security import (
    MAX_MESSAGE_BYTES,
    BridgeSecurityError,
    assert_known_fields,
    assert_loopback_host,
    assert_message_size,
    assert_one_time_token,
    resolve_safe_path,
)


def test_loopback_only_binding() -> None:
    assert_loopback_host("127.0.0.1")
    assert_loopback_host("::1")
    with pytest.raises(BridgeSecurityError):
        assert_loopback_host("0.0.0.0")
    with pytest.raises(BridgeSecurityError):
        assert_loopback_host("192.168.1.10")


def test_message_size_limit_and_fuzz_oversized() -> None:
    assert_message_size(b"x" * 128)
    with pytest.raises(BridgeSecurityError):
        assert_message_size(b"x" * (MAX_MESSAGE_BYTES + 1))
    with pytest.raises(BridgeSecurityError):
        assert_message_size("y" * (MAX_MESSAGE_BYTES + 8))


def test_unknown_fields_rejected() -> None:
    assert_known_fields({"type": "hello", "token": "t"}, {"type", "token"})
    with pytest.raises(BridgeSecurityError):
        assert_known_fields({"type": "hello", "evil": True}, {"type", "token"})


def test_one_time_token_enforced() -> None:
    assert_one_time_token("abc", "abc", consumed=False)
    with pytest.raises(BridgeSecurityError):
        assert_one_time_token("abc", "abc", consumed=True)
    with pytest.raises(BridgeSecurityError):
        assert_one_time_token("nope", "abc", consumed=False)


def test_path_traversal_rejected(tmp_path) -> None:
    root = tmp_path / "bridge_root"
    root.mkdir()
    safe = resolve_safe_path(root, "maps/office.yaml")
    assert safe == (root / "maps/office.yaml").resolve()
    with pytest.raises(BridgeSecurityError):
        resolve_safe_path(root, "../secrets.txt")
    with pytest.raises(BridgeSecurityError):
        resolve_safe_path(root, "/etc/passwd")
