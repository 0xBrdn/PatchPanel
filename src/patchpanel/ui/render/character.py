from pathlib import Path
from typing import Annotated

import msgspec
import pygame

from patchpanel.core.assets import NonBlank
from patchpanel.core.loader import SchemaError, load_yaml
from patchpanel.ui.render.atlas import SpriteAtlas

HexColor = Annotated[str, msgspec.Meta(pattern=r"^#[0-9a-fA-F]{6}$")]


class CharacterLayer(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    sprite: NonBlank
    palette: dict[HexColor, HexColor] = msgspec.field(default_factory=dict)
    tint: HexColor | None = None

    def image(self, atlas: SpriteAtlas) -> pygame.Surface:
        source = atlas.get(self.sprite)
        if not self.palette and self.tint is None:
            return source
        image = pygame.Surface(source.get_size(), pygame.SRCALPHA)
        image.blit(source, (0, 0))
        if self.palette:
            colors = {tuple(pygame.Color(key))[:3]: pygame.Color(value) for key, value in self.palette.items()}
            for y in range(image.get_height()):
                for x in range(image.get_width()):
                    r, g, b, alpha = image.get_at((x, y))
                    replacement = colors.get((r, g, b))
                    if replacement is not None:
                        image.set_at((x, y), (replacement.r, replacement.g, replacement.b, alpha))
        if self.tint is not None:
            image.fill(pygame.Color(self.tint), special_flags=pygame.BLEND_RGB_MULT)
        return image


class CharacterSpec(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    body: CharacterLayer
    outfit: CharacterLayer | None = None
    accessory: CharacterLayer | None = None
    vest: CharacterLayer | None = None

    def compose(self, atlas: SpriteAtlas) -> pygame.Surface:
        body = self.body.image(atlas)
        image = pygame.Surface(body.get_size(), pygame.SRCALPHA)
        image.blit(body, (0, 0))
        for layer in (self.outfit, self.accessory, self.vest):
            if layer is not None:
                overlay = layer.image(atlas)
                if overlay.get_size() != image.get_size():
                    raise ValueError(f"Character layer {layer.sprite!r} must match the body dimensions")
                image.blit(overlay, (0, 0))
        return image


def load_character(path: Path) -> CharacterSpec:
    data = load_yaml(path)
    try:
        return msgspec.convert(data, CharacterSpec)
    except msgspec.ValidationError as error:
        raise SchemaError(f"{path}: {error}") from error
