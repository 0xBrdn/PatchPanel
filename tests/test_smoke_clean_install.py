"""Regression tests for the same archive checker used by release builds."""

import hashlib
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "tools/smoke_clean_install.py"


@pytest.mark.parametrize("damage", ["checksum", "runtime", "pck", None])
def test_archive_checks(tmp_path: Path, damage: str | None) -> None:
    archive = tmp_path / "PatchPanel-test-Windows-x86_64.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("PatchPanel/PatchPanel.exe", b"MZ")
        z.writestr(
            "PatchPanel/python/python.exe", b"bad" if damage == "runtime" else b"MZ"
        )
        z.writestr("PatchPanel/licenses/LICENSE", b"own-made")
        z.writestr("PatchPanel/scenarios/sandbox/office.yaml", b"{}")
        if damage != "pck":
            z.writestr("PatchPanel/PatchPanel.pck", b"GDPC")
    checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
    (tmp_path / "SHA256SUMS").write_text(f"{checksum}  {archive.name}\n")
    if damage == "checksum":
        archive.write_bytes(b"modified")
    result = subprocess.run(
        [sys.executable, SCRIPT, "--contents-only", archive],
        check=False,
        capture_output=True,
        text=True,
    )
    assert (result.returncode == 0) == (damage is None), result.stderr
    if damage:
        assert "ValueError:" in result.stderr
    else:
        assert "Native launch skipped" in result.stdout
