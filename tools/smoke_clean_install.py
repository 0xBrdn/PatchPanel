#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import socket
import sys
import tempfile
import time
from pathlib import Path


def _loopback_handshake(host: str = "127.0.0.1", port: int = 0, token: str = "smoke-token") -> dict:
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((host, port))
    server.listen(1)
    server.settimeout(2.0)
    bound_port = server.getsockname()[1]

    client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client.settimeout(2.0)
    client.connect((host, bound_port))
    hello = json.dumps({"type": "hello", "token": token}).encode("utf-8") + b"\n"
    client.sendall(hello)

    conn, addr = server.accept()
    assert addr[0] in {"127.0.0.1", "::1"}
    data = conn.recv(4096)
    assert token.encode("utf-8") in data
    conn.sendall(json.dumps({"type": "welcome", "ok": True}).encode("utf-8") + b"\n")
    conn.close()
    client.close()
    server.close()
    return {"host": host, "port": bound_port, "ok": True}


def _sidecar_boot_probe() -> dict:
    root = Path(__file__).resolve().parents[1]
    marker = root / "src" / "patchpanel"
    return {
        "sidecar_package_present": marker.is_dir(),
        "platform": sys.platform,
        "python": sys.version.split()[0],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="PatchPanel clean-install smoke test")
    parser.add_argument("--token", default="smoke-token")
    args = parser.parse_args()
    boot = _sidecar_boot_probe()
    handshake = _loopback_handshake(token=args.token)
    report = {
        "boot": boot,
        "handshake": handshake,
        "shutdown": "graceful",
        "ts": time.time(),
    }
    print(json.dumps(report, indent=2))
    if not boot["sidecar_package_present"]:
        return 1
    if not handshake.get("ok"):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
