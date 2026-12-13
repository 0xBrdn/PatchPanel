"""Check an extracted distribution, including Godot and all 31 simulation starts."""

import argparse
import hashlib
import os
import platform
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from pathlib import Path


def check(archive: Path, contents_only: bool = False) -> None:
    manifest = (archive.parent / "SHA256SUMS").read_text().splitlines()
    with archive.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if f"{actual}  {archive.name}" not in manifest:
        raise ValueError(f"{archive.name} has an unexpected checksum")
    with tempfile.TemporaryDirectory(prefix="PatchPanel test ") as temp:
        root = Path(temp)
        if archive.name.endswith("-macOS-arm64.zip"):
            if sys.platform != "darwin" or platform.machine() != "arm64":
                raise ValueError("Check the signed app on an Apple Silicon Mac")
            subprocess.run(["ditto", "-x", "-k", archive, root], check=True)
            app = root / "PatchPanel.app"
            subprocess.run(
                ["codesign", "--verify", "--deep", "--strict", app], check=True
            )
            exe = app / "Contents/MacOS/PatchPanel"
            data = app / "Contents/Resources"
            runtime = data / "simulation/patchpanel-sidecar"
        else:
            data = root / "PatchPanel"
            if archive.name.endswith("-Linux-x86_64.tar.gz"):
                with tarfile.open(archive) as tar:
                    tar.extractall(root, filter="data")
                exe, runtime = (
                    data / "PatchPanel.x86_64",
                    data / "python/bin/python3.12",
                )
                magic = b"\x7fELF"
            elif archive.name.endswith("-Windows-x86_64.zip"):
                with zipfile.ZipFile(archive) as z:
                    z.extractall(root)
                exe, runtime = data / "PatchPanel.exe", data / "python/python.exe"
                magic = b"MZ"
            else:
                raise ValueError(f"Unknown distribution {archive.name}")
            for binary in (exe, runtime):
                with binary.open("rb") as stream:
                    if stream.read(len(magic)) != magic:
                        raise ValueError(f"Incorrect executable format for {binary}")

        for item in (
            exe,
            runtime,
            data / "PatchPanel.pck",
            data / "licenses/LICENSE",
            data / "scenarios/sandbox/office.yaml",
        ):
            if not item.is_file() or not item.stat().st_size:
                raise ValueError(f"Missing game data {item}")
        if contents_only:
            print(f"{archive.name} contents OK. Native launch skipped.")
            return
        profile = root / "profile"
        profile.mkdir()
        log = root / "launch.log"
        env = os.environ.copy()
        for key in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV"):
            env.pop(key, None)
        for key in (
            "HOME",
            "APPDATA",
            "USERPROFILE",
            "XDG_DATA_HOME",
            "XDG_CONFIG_HOME",
        ):
            env[key] = str(profile)
        env["PATH"] = (
            str(Path(env["SYSTEMROOT"]) / "System32")
            if os.name == "nt"
            else "/usr/bin:/bin"
        )
        proc = subprocess.run(
            [exe, "--headless", "--log-file", log, "--", "--verify-package"],
            env=env,
            cwd=profile,
            timeout=180,
            check=False,
            capture_output=True,
        )
        output = log.read_text(encoding="utf-8") if log.exists() else ""
        errors = proc.stderr.decode(errors="replace")
        if (
            proc.returncode
            or "PATCHPANEL_PACKAGE_OK 31" not in output
            or "ERROR:" in output + errors
        ):
            raise RuntimeError(
                f"Game verification failed ({proc.returncode})\n{output}\n{errors}"
            )
        print(output.strip())
        if errors.strip():
            print(errors, file=sys.stderr)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument(
        "--contents-only", action="store_true", help="Do not launch a foreign binary"
    )
    args = parser.parse_args()
    check(args.archive.resolve(), args.contents_only)
