"""Build the three portable desktop archives on a native Apple Silicon Mac."""

import hashlib
import importlib.metadata
import json
import platform
import re
import shutil
import subprocess
import sys
import sysconfig
import tarfile
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
OUTPUT = ROOT / "dist/releases"
GODOT = "4.7.2"
PRESETS = {
    "macOS-arm64": ("macOS", "PatchPanel.app"),
    "Linux-x86_64": ("Linux/X11", "PatchPanel.x86_64"),
    "Windows-x86_64": ("Windows Desktop", "PatchPanel.exe"),
}
GODOT_LICENSES = {
    "LICENSE": "b0435e3b3e4e55238f05f4b306f30524a1b2e20147810d436eaa554fa6855c80",
    "COPYRIGHT": "cb1980c88089573bcacd7221d777c689bb8bbd778799f24c27fca0fe5f774d6d",
}


def run(*command):
    subprocess.run(command, cwd=ROOT, check=True)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def dependency(path, url, checksum):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        tmp = path.with_suffix(".part")
        run(
            "curl",
            "--fail",
            "--location",
            "--silent",
            "--show-error",
            "--retry",
            "2",
            "--proto",
            "=https",
            url,
            "--output",
            tmp,
        )
        tmp.replace(path)
    if digest(path) != checksum.removeprefix("sha256:"):
        raise ValueError(f"Unexpected SHA-256 for {path}")
    return path


def add_portable_python(folder, windows):
    """Use target-native CPython and binary wheels. Never run foreign executables here."""
    site = (
        folder
        / ("python/Lib" if windows else "python/lib/python3.12")
        / "site-packages"
    )
    manifest = json.loads((ROOT / "packaging/portable-runtimes.json").read_text())
    for name, size, checksum, url in manifest:
        if windows != ("pc-windows" in name or "win_amd64" in name):
            continue
        path = dependency(BUILD / "downloads" / name, url, checksum)
        if path.stat().st_size != size:
            raise ValueError(name)
        if name.endswith(".tar.gz"):
            with tarfile.open(path) as runtime:
                # Terminfo contains case-sensitive alias pairs that collide on APFS.
                # Neither the terminal database nor package installers are used by the game.
                skip = (
                    "/share/terminfo/",
                    "/__pycache__/",
                    "/site-packages/pip",
                    "/bin/pip",
                    "/Scripts/pip",
                )
                members = (
                    m for m in runtime if not any(part in m.name for part in skip)
                )
                runtime.extractall(folder, members=members, filter="data")
        else:
            with zipfile.ZipFile(path) as wheel:
                wheel.extractall(site)
    shutil.copytree(
        ROOT / "src/patchpanel",
        site / "patchpanel",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"),
    )
    ext = "pyd" if windows else "so"
    for package in ("msgspec", "yaml"):
        if not any((site / package).glob(f"*.{ext}")):
            raise RuntimeError(f"Missing native extension for {package}")


def add_notices(resources, mac):
    notices = resources / "licenses"
    shutil.copytree(ROOT / "packaging/notices", notices)
    for name in ("LICENSE", "CREDITS.md"):
        shutil.copy2(ROOT / name, notices)
    for name, checksum in GODOT_LICENSES.items():
        url = f"https://raw.githubusercontent.com/godotengine/godot/{GODOT}-stable/{name}.txt"
        source = dependency(BUILD / "licenses" / f"Godot-{name}.txt", url, checksum)
        shutil.copy2(source, notices)
    if mac:
        shutil.copy2(
            Path(sysconfig.get_path("stdlib")) / "LICENSE.txt", notices / "Python.txt"
        )
        for package in ("msgspec", "PyYAML", "pyinstaller"):
            dist = importlib.metadata.distribution(package)
            license_file = next(
                f
                for f in dist.files
                if f.name in ("COPYING.txt", "LICENSE")
                and ".dist-info/licenses/" in str(f)
            )
            shutil.copy2(dist.locate_file(license_file), notices / f"{package}.txt")


def package(stage, target, version):
    preset, binary = PRESETS[target]
    folder = stage / target / "PatchPanel"
    folder.mkdir(parents=True)
    exe = folder / binary
    run("godot", "--headless", "--path", "client", "--export-release", preset, exe)
    mac = target == "macOS-arm64"
    resources = exe / "Contents/Resources" if mac else folder
    if not (resources / "PatchPanel.pck").is_file():
        raise RuntimeError(f"Missing game data for {target}")
    shutil.copytree(
        ROOT / "scenarios",
        resources / "scenarios",
        ignore=shutil.ignore_patterns(".DS_Store", "__pycache__"),
    )
    add_notices(resources, mac)
    name = stage / f"PatchPanel-{version}-{target}"
    if mac:
        # Official templates are universal. Ship only the slice matching the simulation.
        godot = exe / "Contents/MacOS/PatchPanel"
        run("lipo", godot, "-thin", "arm64", "-output", godot)
        shutil.copytree(
            ROOT / "dist/patchpanel-runtime", resources / "simulation", symlinks=True
        )
        run("codesign", "--force", "--sign", "-", exe)
        run("codesign", "--verify", "--deep", "--strict", exe)
        archive = Path(f"{name}.zip")
        run("ditto", "-c", "-k", "--norsrc", "--keepParent", exe, archive)
        return archive

    windows = target == "Windows-x86_64"
    add_portable_python(folder, windows)
    if not windows:
        exe.chmod(0o755)
    return Path(
        shutil.make_archive(
            str(name), "zip" if windows else "gztar", folder.parent, folder.name
        )
    )


def main():
    if (
        sys.platform != "darwin"
        or platform.machine() != "arm64"
        or sys.version_info[:2] != (3, 12)
    ):
        sys.exit(
            "Use native CPython 3.12 on an Apple Silicon Mac to build all targets."
        )
    if not subprocess.check_output(["godot", "--version"], text=True).startswith(
        GODOT + ".stable"
    ):
        sys.exit(f"Install Godot {GODOT} stable and its export templates.")
    project = (ROOT / "client/project.godot").read_text()
    version = re.search(r'^config/version="([0-9a-z.-]+)"$', project, re.MULTILINE)[1]
    BUILD.mkdir(exist_ok=True)
    run("godot", "--headless", "--path", "client", "--import")
    run(
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "packaging/patchpanel_sidecar.spec",
    )
    with tempfile.TemporaryDirectory(dir=BUILD) as tmp:
        stage = Path(tmp)
        archives = [package(stage, target, version) for target in PRESETS]
        sums = stage / "SHA256SUMS"
        sums.write_text("".join(f"{digest(a)}  {a.name}\n" for a in archives))
        OUTPUT.mkdir(parents=True, exist_ok=True)
        for artifact in [*archives, sums]:
            print(artifact.replace(OUTPUT / artifact.name))


if __name__ == "__main__":
    main()
