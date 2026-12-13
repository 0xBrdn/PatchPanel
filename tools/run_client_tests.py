"""Run Godot scripts in separate profiles so settings and game saves never leak across tests."""

import os
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    tests = sorted((ROOT / "client/tests").glob("test_*.gd"))
    if not tests:
        raise SystemExit("No client tests found")
    failures = []
    for script in tests:
        with tempfile.TemporaryDirectory() as home:
            env = os.environ.copy()
            for key in (
                "HOME",
                "XDG_DATA_HOME",
                "XDG_CONFIG_HOME",
                "APPDATA",
                "USERPROFILE",
            ):
                env[key] = home
            try:
                result = subprocess.run(
                    [
                        "godot",
                        "--headless",
                        "--path",
                        "client",
                        "--script",
                        f"res://tests/{script.name}",
                    ],
                    cwd=ROOT,
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    timeout=60,
                    check=False,
                    text=True,
                    errors="replace",
                )
            except subprocess.TimeoutExpired:
                failures.append(script.name)
                print(f"{script.name} timed out")
                continue
            if (
                result.returncode
                or "ERROR:" in result.stdout
                or "Assertion failed" in result.stdout
            ):
                failures.append(script.name)
                print(f"{script.name} failed\n{result.stdout}")
    print(f"{len(tests) - len(failures)} of {len(tests)} Godot tests passed")
    if failures:
        raise SystemExit(", ".join(failures))


if __name__ == "__main__":
    main()
