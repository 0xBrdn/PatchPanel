from collections.abc import Set
from math import isfinite
from pathlib import Path
from typing import Annotated

import msgspec

from patchpanel.core.assets import NonBlank
from patchpanel.core.loader import SchemaError, load_yaml

type TileCount = Annotated[int, msgspec.Meta(ge=1)]


class DecorLight(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    radius_tiles: float
    intensity: float
    color: Annotated[str, msgspec.Meta(pattern=r"^#[0-9a-fA-F]{6}$")] = "#ffffff"

    def __post_init__(self) -> None:
        if not isfinite(self.radius_tiles) or self.radius_tiles <= 0:
            raise ValueError("Light radius must be finite and positive")
        if not 0 <= self.intensity <= 1:
            raise ValueError("Light intensity must be between zero and one")


class Decor(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    decor_id: NonBlank
    sprite: NonBlank
    footprint: tuple[TileCount, TileCount]
    collision: bool
    interactive: bool = False
    light: DecorLight | None = None
    noise: float = 0.0
    sound: NonBlank | None = None

    def __post_init__(self) -> None:
        if not isfinite(self.noise) or self.noise < 0:
            raise ValueError("Noise level must be finite and nonnegative")


class _Catalog(msgspec.Struct, forbid_unknown_fields=True):
    decor: tuple[Decor, ...]


def load_decor_catalog(
    path: Path, *, sprite_ids: Set[str] | None = None, sound_ids: Set[str] | None = None,
) -> dict[str, Decor]:
    """Load decor indexed by ID. Footprints are width and height in tiles."""
    data = load_yaml(path)
    try:
        entries = msgspec.convert(data, _Catalog).decor
    except ValueError as error:
        raise SchemaError(f"{path}: {error}") from error
    catalog: dict[str, Decor] = {}
    for entry in entries:
        if entry.decor_id in catalog:
            raise SchemaError(f"{path}: duplicate decor ID {entry.decor_id!r}")
        if sprite_ids is not None and entry.sprite not in sprite_ids:
            raise SchemaError(f"{path}: {entry.decor_id}: unknown sprite {entry.sprite!r}")
        if sound_ids is not None and entry.sound is not None and entry.sound not in sound_ids:
            raise SchemaError(f"{path}: {entry.decor_id}: unknown sound {entry.sound!r}")
        catalog[entry.decor_id] = entry
    return catalog
