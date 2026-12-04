import pytest

pygame = pytest.importorskip("pygame")

from patchpanel.ui.render.tilemap import TILE, WALL, ChunkTiles, TilemapRenderer
from patchpanel.ui.theme import BACKGROUND, SURFACE


def test_wall_connections_cross_chunks_and_refresh_on_both_sides_of_a_door(monkeypatch: pytest.MonkeyPatch) -> None:
    renderer = TilemapRenderer()
    bounds = pygame.Rect(0, 0, 24, 4)
    screen = pygame.Surface((bounds.width * TILE, bounds.height * TILE))
    built = []
    original = renderer._render_chunk

    def build(tiles: ChunkTiles) -> pygame.Surface:
        built.append(tiles)
        return original(tiles)

    monkeypatch.setattr(renderer, "_render_chunk", build)
    renderer.update([bounds], [])
    renderer.draw(screen)
    assert len(built) == 3
    assert screen.get_at((8 * TILE - 1, TILE // 2))[:3] == WALL
    assert screen.get_at((8 * TILE, TILE // 2))[:3] == WALL
    renderer.update([bounds.copy()], [])
    renderer.draw(screen)
    assert len(built) == 3
    renderer.update([bounds], [(8, 0)])
    renderer.draw(screen)
    assert len(built) == 5
    assert screen.get_at((8 * TILE - 1, TILE // 2))[:3] == BACKGROUND
    assert screen.get_at((8 * TILE + TILE // 2, TILE // 2))[:3] == SURFACE
    renderer.update([], [])
    renderer.draw(screen)
    assert screen.get_at((TILE // 2, TILE // 2))[:3] == BACKGROUND
