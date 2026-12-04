from pathlib import Path

import msgspec
import pygame

from patchpanel.core.assets import NonBlank, load_asset_catalog
from patchpanel.core.loader import SchemaError


class Sprite(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    id: NonBlank
    sheet: NonBlank
    rect: tuple[int, int, int, int] | None = None

    def __post_init__(self) -> None:
        if self.rect is not None:
            x, y, width, height = self.rect
            if min(x, y) < 0 or min(width, height) <= 0:
                raise ValueError("Invalid sprite rectangle")


class SpriteAtlas:
    def __init__(self, path: Path) -> None:
        data, assets = load_asset_catalog(path, allow_missing_sprites=True)
        try:
            sprites = msgspec.convert(data.get("sprites", []), tuple[Sprite, ...])
        except ValueError as error:
            raise SchemaError(f"{path}: {error}") from error
        self._root = path.parent.resolve()
        self._sprites: dict[str, Sprite] = {}
        for sprite in sprites:
            if sprite.id in self._sprites:
                raise SchemaError(f"{path}: duplicate sprite ID {sprite.id!r}")
            if sprite.sheet not in assets or assets[sprite.sheet].type != "sprite":
                raise SchemaError(f"{path}: unregistered sprite sheet {sprite.sheet!r}")
            self._sprites[sprite.id] = sprite
        self._sheets: dict[str, pygame.Surface | None] = {}
        self._images: dict[tuple[str | None, tuple[int, int] | None], pygame.Surface] = {}
        self._missing = pygame.Surface((8, 8))
        self._missing.fill((32, 32, 32))
        for corner in ((0, 0), (4, 4)):
            self._missing.fill((255, 0, 255), (*corner, 4, 4))

    def _frame(self, sprite: Sprite) -> pygame.Surface:
        if sprite.sheet not in self._sheets:
            sheet_path = (self._root / sprite.sheet).resolve()
            if not sheet_path.is_relative_to(self._root):
                raise SchemaError(f"Sprite sheet is outside the asset directory: {sprite.sheet}")
            try:
                self._sheets[sprite.sheet] = pygame.image.load(sheet_path)
            except (FileNotFoundError, pygame.error):
                self._sheets[sprite.sheet] = None
        sheet = self._sheets[sprite.sheet]
        if sheet is None:
            return self._missing
        if sprite.rect is None:
            return sheet
        if not sheet.get_rect().contains(sprite.rect):
            raise SchemaError(f"Sprite rectangle outside sheet: {sprite.id}")
        return sheet.subsurface(sprite.rect)

    def get(self, sprite_id: str, size: tuple[int, int] | None = None) -> pygame.Surface:
        """Return a shared, read-only frame at the requested pixel dimensions."""
        if size is not None and (len(size) != 2 or any(type(n) is not int or n <= 0 for n in size)):
            raise ValueError("Sprite dimensions must be positive integers")
        sprite = self._sprites.get(sprite_id)
        key = sprite_id if sprite else None, size
        if key not in self._images:
            if size is None:
                image = self._frame(sprite) if sprite else self._missing
            else:
                original = self.get(sprite_id)
                image = original if size == original.get_size() else pygame.transform.scale(original, size)
            self._images[key] = image
        return self._images[key]
