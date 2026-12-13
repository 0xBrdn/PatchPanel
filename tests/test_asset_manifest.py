from pathlib import Path

import pytest
import yaml

from patchpanel.core.assets import load_asset_manifest
from patchpanel.core.loader import SchemaError

ASSETS = Path(__file__).resolve().parents[1] / "assets"


def test_every_shipped_asset_has_a_license_entry() -> None:
    entries = load_asset_manifest(ASSETS / "manifest.yaml")
    files = {path.relative_to(ASSETS).as_posix() for path in ASSETS.rglob("*") if path.is_file()}
    assert entries.keys() == files - {"manifest.yaml", "CREDITS.md"}


def test_godot_assets_are_local_and_covered_by_the_manifest() -> None:
    root = ASSETS.parent / "client"
    entries = load_asset_manifest(root / "manifest.yaml")
    files = [
        root / "codex_pack.json", root / "theme/v3.yaml",
        *(root / "audio").glob("*.wav"), *(root / "brand").glob("*.png"),
    ]
    assert entries.keys() == {path.relative_to(root).as_posix() for path in files}
    assert not any(path.is_symlink() for path in files)


@pytest.fixture
def manifest(tmp_path: Path) -> Path:
    root = tmp_path / "assets"
    (root / "audio").mkdir(parents=True)
    (root / "audio/lift_bell.wav").touch()
    return root / "manifest.yaml"


def write_manifest(destination: Path, **fields: str) -> None:
    entry = {"path": "audio/lift_bell.wav", "type": "audio", "license": "own-made", "source": "PatchPanel"}
    destination.write_text(yaml.safe_dump({"assets": [entry | fields]}), encoding="utf-8")


def test_load_asset_metadata(manifest: Path) -> None:
    write_manifest(manifest)
    asset = load_asset_manifest(manifest)["audio/lift_bell.wav"]
    assert (asset.type, asset.license, asset.source) == ("audio", "own-made", "PatchPanel")


@pytest.mark.parametrize("license_value", ["", "  "])
def test_blank_license_is_rejected(manifest: Path, license_value: str) -> None:
    write_manifest(manifest, license=license_value)
    with pytest.raises(SchemaError, match="license"):
        load_asset_manifest(manifest)


@pytest.mark.parametrize("name", ["../outside", "/outside", "C:/outside", r"..\outside"])
def test_nonlocal_paths_are_rejected(manifest: Path, name: str) -> None:
    write_manifest(manifest, path=name)
    with pytest.raises(SchemaError, match="relative asset path"):
        load_asset_manifest(manifest)


def test_symlink_cannot_escape_asset_directory(manifest: Path, tmp_path: Path) -> None:
    outside = tmp_path / "outside.wav"
    outside.touch()
    (manifest.parent / "link.wav").symlink_to(outside)
    write_manifest(manifest, path="link.wav")
    with pytest.raises(SchemaError, match="inside"):
        load_asset_manifest(manifest)
