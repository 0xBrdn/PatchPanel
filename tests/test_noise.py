from pathlib import Path

import pytest

from patchpanel.core.actor import Actor
from patchpanel.core.events import EventBus, FootstepEmitted, NoiseEmitted
from patchpanel.core.spatial.grid import Surface, Tile, TileGrid
from patchpanel.core.spatial.noise import MovementMode, can_hear, footstep_level, received_level
from patchpanel.core.topology import World, load_world, save_world
from patchpanel.core.world import Room


@pytest.mark.parametrize("surface", list(Surface))
def test_footsteps_grow_louder_with_movement_mode(surface: Surface) -> None:
    sneak, walk, run = (footstep_level(surface, mode) for mode in MovementMode)
    assert 0 < sneak < walk < run
    assert footstep_level(Surface.CARPET, MovementMode.WALK) < footstep_level(Surface.METAL_GRATING, MovementMode.WALK)


def test_successful_step_emits_one_localized_noise(tmp_path: Path) -> None:
    grid = TileGrid(((Tile(Surface.CARPET), Tile(Surface.TILE), Tile(Surface.CONCRETE, blocks_movement=True)),))
    actor = Actor("player", "office", (0, 0), movement_mode=MovementMode.RUN)
    events = EventBus()
    sounds: list[NoiseEmitted] = []
    steps: list[FootstepEmitted] = []
    events.subscribe(NoiseEmitted, sounds.append)
    events.subscribe(FootstepEmitted, steps.append)
    assert not actor.step((1, 0), grid, events, closed_doors={(1, 0)})
    assert actor.step((1, 0), grid, events)
    assert not actor.step((1, 0), grid, events)
    assert not actor.step((2, 0), grid, events)
    assert actor.position == (1, 0)
    assert sounds == steps == [FootstepEmitted("player", "office", (1, 0),
        footstep_level(Surface.TILE, MovementMode.RUN), Surface.TILE, MovementMode.RUN)]
    path = tmp_path / "map.yaml"
    save_world(World([Room("office", "Office")], actors=[actor]), path)
    assert load_world(path).actors == [actor]


def test_distance_walls_and_closed_doors_reduce_received_level() -> None:
    tile = Tile(Surface.TILE)
    wall = Tile(Surface.CONCRETE, blocks_movement=True)
    grid = TileGrid(((tile, wall, tile, tile),))
    start, end = (0, 0), (3, 0)
    assert received_level(grid, start, start, 1) == 1
    assert received_level(grid, start, end, 1) == 1 / 16
    doors = {(2, 0)}
    assert can_hear(grid, start, end, 1, 1 / 32, closed_doors=doors)
    assert not can_hear(grid, end, start, 1, 0.04, closed_doors=doors)
    assert not can_hear(grid, start, (-1, 0), 1, 0.001)
