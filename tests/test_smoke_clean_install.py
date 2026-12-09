from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_smoke_script_runs_loopback_handshake() -> None:
    script = ROOT / "tools" / "smoke_clean_install.py"
    proc = subprocess.run(
        [sys.executable, str(script), "--token", "unit-token"],
        check=True,
        capture_output=True,
        text=True,
    )
    report = json.loads(proc.stdout)
    assert report["boot"]["sidecar_package_present"] is True
    assert report["handshake"]["ok"] is True
    assert report["handshake"]["host"] in {"127.0.0.1", "::1"}
    assert report["shutdown"] == "graceful"
