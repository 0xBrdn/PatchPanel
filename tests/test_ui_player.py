from pathlib import Path

import pytest

pygame = pytest.importorskip("pygame")

from patchpanel.core.settings import PlayerLook, Settings
from patchpanel.ui.player import HALF_SIZE, SPEED, Player
from patchpanel.ui.room_map import TILE, example_map

pytestmark = pytest.mark.v1


def test_diagonal_speed_and_wall_sliding():
    layout = example_map()
    player = Player.spawn(layout)
    start = player.position.copy()
    player.move(pygame.Vector2(1, 1), 0.1, layout)
    assert start.distance_to(player.position) == pytest.approx(SPEED * 0.1)

    player.position.update(3 * TILE + HALF_SIZE, 8 * TILE)
    start = player.position.copy()
    player.move(pygame.Vector2(-1, 1), 0.1, layout)
    assert player.position.x == start.x
    assert player.position.y > start.y


@pytest.mark.parametrize("locked, opened, crosses", [(True, True, False), (False, False, False), (False, True, True)])
def test_door_collision(locked, opened, crosses):
    layout = example_map()
    door = layout.world.doors[0]
    door.locked = locked
    if opened:
        layout.open_doors.add(door.id)
    x, y = layout.doors[door.id]
    player = Player(pygame.Vector2((x - 0.5) * TILE, (y + 0.5) * TILE))
    player.move(pygame.Vector2(1, 0), 0.5, layout)
    if crosses:
        assert player.position.x > (x + 1) * TILE
    else:
        assert player.position.x + HALF_SIZE <= x * TILE


def test_spawn_uses_saved_player_look(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    look = PlayerLook(name="Robin", body_color="#aa7755", outfit_color="#224466", hat="cap", vest="reflective")
    Settings(player_look=look).save(path)

    player = Player.spawn(example_map(), look=Settings.load(path).player_look)
    assert player is not None
    assert player.look == look
