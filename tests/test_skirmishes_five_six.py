from pathlib import Path

import pygame
import pytest

from patchpanel.core.mission_monitor import Outcome
from patchpanel.ui.gadget_wheel import GadgetWheel
from patchpanel.ui.menu import scenarios
from patchpanel.ui.player import Player
from patchpanel.ui.room_map import TILE


@pytest.mark.parametrize("seen", [False, True])
def test_gallery_run_requires_arrival_without_a_sighting(seen: bool) -> None:
    choices = scenarios(Path(__file__).resolve().parents[1] / "scenarios")
    layout, mission = next(s for s in choices if s.name.startswith("Skirmish · 05")).start("Red")
    world = layout.world
    actor = world.actors[0]
    camera, = layout.cameras
    if seen:
        actor.position = (10, 6)
        assert camera.scan(world) == ("player",)
    actor.position = (13, 8)
    assert not camera.scan(world)
    assert mission.advance(50) == (Outcome.RUNNING if seen else Outcome.WON)


def test_staff_crossing_opens_the_door_after_badge_copy() -> None:
    choices = scenarios(Path(__file__).resolve().parents[1] / "scenarios")
    layout, mission = next(s for s in choices if s.name.startswith("Skirmish · 06")).start("Red")
    world = layout.world
    holder = world.actors[0]
    holder.position = (14, 8)
    wheel = GadgetWheel(world, holder)
    wheel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    for _ in range(90):
        world.clock.advance()
    assert mission.advance(1500) == Outcome.RUNNING
    assert mission.results["Copy the exercise badge"]
    assert not layout.walkable((15, 8))
    for _ in range(390):
        world.clock.advance()
    assert layout.walkable((15, 8))
    player = Player((pygame.Vector2(holder.position) + (0.5, 0.5)) * TILE)
    player.move(pygame.Vector2(1, 0), 0.5, layout)
    holder.position = int(player.position.x // TILE), int(player.position.y // TILE)
    assert layout.rooms["studio"].inflate(-2, -2).collidepoint(holder.position)
    holder.room_id = "studio"
    assert mission.advance(6500) == Outcome.WON
