from pathlib import Path

import pytest
import yaml

from patchpanel.core.assets import load_asset_manifest
from patchpanel.core.loader import SchemaError

pygame = pytest.importorskip("pygame")
from patchpanel.ui.render.atlas import SpriteAtlas


def catalog(root: Path, sheet: str = "sheet.png") -> Path:
    path = root / "manifest.yaml"
    path.write_text(yaml.safe_dump({
        "assets": [dict(path=sheet, type="sprite", license="MIT", source="fixture")],
        "sprites": [dict(id="pair", sheet=sheet, rect=[1, 0, 2, 1]), dict(id="whole", sheet=sheet)],
    }), encoding="utf-8")
    return path


def test_frames_share_a_cached_sheet_and_scale_without_blending(tmp_path: Path) -> None:
    sheet = pygame.Surface((3, 1), pygame.SRCALPHA)
    sheet.set_at((1, 0), (255, 0, 0, 220))
    sheet.set_at((2, 0), (0, 255, 0, 0))
    pygame.image.save(sheet, tmp_path / "sheet.png")
    atlas = SpriteAtlas(catalog(tmp_path))
    frame = atlas.get("pair")
    (tmp_path / "sheet.png").unlink()
    assert frame.get_parent() is atlas.get("whole")
    scaled = atlas.get("pair", (4, 2))
    assert scaled is atlas.get("pair", (4, 2))
    assert [scaled.get_at((x, 1)) for x in range(4)] == [frame.get_at((x // 2, 0)) for x in range(4)]


def test_missing_sprites_have_a_placeholder_but_audits_remain_strict(tmp_path: Path) -> None:
    path = catalog(tmp_path)
    atlas = SpriteAtlas(path)
    assert atlas.get("pair") is atlas.get("unknown")
    assert atlas.get("unknown", (16, 16)).get_at((0, 0)) != atlas.get("unknown", (16, 16)).get_at((8, 0))
    with pytest.raises(SchemaError):
        load_asset_manifest(path)
    with pytest.raises(SchemaError):
        SpriteAtlas(catalog(tmp_path, "../absent.png"))
