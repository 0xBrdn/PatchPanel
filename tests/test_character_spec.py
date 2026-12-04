from pathlib import Path

import pytest
import yaml

from patchpanel.core.loader import SchemaError

pygame = pytest.importorskip("pygame")
from patchpanel.ui.render.atlas import SpriteAtlas
from patchpanel.ui.render.character import load_character


def test_composition_orders_layers_and_preserves_atlas_colors(tmp_path: Path) -> None:
    sheet = pygame.Surface((4, 4), pygame.SRCALPHA)
    for row, color in enumerate(("red", "green", "blue", "white")):
        sheet.fill(color, (row, row, 4 - row, 1))
    sheet.set_at((0, 0), (255, 0, 0, 123))
    pygame.image.save(sheet, tmp_path / "sheet.png")
    sprites = ["body", "shirt", "scarf", "vest"]
    manifest = tmp_path / "manifest.yaml"
    manifest.write_text(yaml.safe_dump({
        "assets": [dict(path="sheet.png", type="sprite", license="MIT", source="fixture")],
        "sprites": [dict(id=name, sheet="sheet.png", rect=[0, row, 4, 1]) for row, name in enumerate(sprites)],
    }), encoding="utf-8")
    atlas = SpriteAtlas(manifest)
    path = tmp_path / "character.yaml"
    path.write_text(
        'body: {sprite: body, palette: {"#ff0000": "#ffffff", "#ffffff": "#000000"}, tint: "#808040"}\n'
        'outfit: {sprite: shirt}\naccessory: {sprite: scarf}\nvest: {sprite: vest}\n',
        encoding="utf-8",
    )
    image = load_character(path).compose(atlas)
    assert [tuple(image.get_at((x, 0))) for x in range(4)] == [
        (128, 128, 64, 123), (0, 255, 0, 255), (0, 0, 255, 255), (255, 255, 255, 255),
    ]
    assert atlas.get("body").get_at((0, 0)) == (255, 0, 0, 123)


@pytest.mark.parametrize("spec", [
    "vest: {sprite: vest}",
    "body: {sprite: base, tint: red}",
    "body: {sprite: base, palette: {red: blue}}",
    "body: {sprite: base, opacity: 1}",
])
def test_invalid_character_spec_reports_source(tmp_path: Path, spec: str) -> None:
    path = tmp_path / "character.yaml"
    path.write_text(spec, encoding="utf-8")
    with pytest.raises(SchemaError, match="character.yaml"):
        load_character(path)
