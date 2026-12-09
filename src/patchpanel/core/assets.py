from pathlib import Path, PureWindowsPath
from typing import Annotated

import msgspec

from patchpanel.core.loader import SchemaError, load_yaml

NonBlank = Annotated[str, msgspec.Meta(pattern=r"\S")]
MAX_MANIFEST_BYTES = 1024 * 1024


class Asset(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    path: NonBlank
    type: NonBlank
    license: NonBlank
    source: NonBlank
    id: str | None = None
    kind: str | None = None
    catalog: str | None = None




def load_asset_catalog(path: Path, *, allow_missing_sprites: bool = False) -> tuple[dict[str, object], dict[str, Asset]]:
    if path.stat().st_size > MAX_MANIFEST_BYTES:
        raise SchemaError(f"{path}: asset manifest exceeds {MAX_MANIFEST_BYTES} bytes")
    data = load_yaml(path)
    try:
        entries = msgspec.convert(data.get("assets"), list[Asset])
    except msgspec.ValidationError as error:
        raise SchemaError(f"{path}: invalid assets list: {error}") from error

    root = path.parent.resolve()
    assets: dict[str, Asset] = {}
    for entry in entries:
        name = entry.path
        parts = name.split("/")
        if (PureWindowsPath(name).drive or "\\" in name or "\x00" in name
                or any(part in {"", ".", ".."} for part in parts)):
            raise SchemaError(f"{path}: expected a relative asset path, got {name!r}")
        optional = allow_missing_sprites and entry.type == "sprite"
        try:
            target = (root / name).resolve(strict=not optional)
        except (OSError, RuntimeError) as error:
            raise SchemaError(f"{path}: cannot resolve asset {name!r}: {error}") from error
        if not target.is_relative_to(root) or (not target.is_file() and not (optional and not target.exists())):
            raise SchemaError(f"{path}: asset {name!r} must be a file inside {root}")
        if name in assets:
            raise SchemaError(f"{path}: duplicate asset path {name!r}")
        assets[name] = entry
    return data, assets


def load_asset_manifest(path: Path) -> dict[str, Asset]:
    return load_asset_catalog(path)[1]
