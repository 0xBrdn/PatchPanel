from pathlib import Path

import pytest

from patchpanel.bridge.gameplay import Gameplay
from patchpanel.bridge.schema import GameAction
from patchpanel.core.events import DoorAccessed
from patchpanel.core.mission_monitor import Outcome


@pytest.mark.parametrize("seen", [False, True])
def test_gallery_run_requires_arrival_without_a_sighting(seen: bool) -> None:
    scenario = next((Path(__file__).resolve().parents[1] / "scenarios/skirmish").glob("05-*.yaml"))
    game = Gameplay(scenario, "Red")
    layout, mission = game.services, game.monitor
    world = layout.world
    actor = world.actors[0]
    camera, = game.cameras
    if seen:
        actor.position = (10, 6)
        assert camera.scan(world) == ("player",)
    actor.position = (13, 8)
    assert not camera.scan(world)
    assert mission.advance(50) == (Outcome.RUNNING if seen else Outcome.WON)


def test_staff_crossing_opens_the_door_after_badge_copy() -> None:
    scenario = next((Path(__file__).resolve().parents[1] / "scenarios/skirmish").glob("06-*.yaml"))
    game = Gameplay(scenario, "Red")
    layout, mission = game.services, game.monitor
    world = layout.world
    holder = world.actors[0]
    holder.position = (14, 8)
    scans = []
    world.cabling.events.subscribe(DoorAccessed, scans.append)
    game.game_action(GameAction("use_gadget", "training-cloner"))
    for _ in range(90):
        world.clock.advance()
    assert mission.advance(1500) == Outcome.RUNNING
    assert mission.results["Copy the exercise badge"]
    assert not any(scan.granted for scan in scans)
    for _ in range(390):
        world.clock.advance()
    assert any(scan.granted for scan in scans)
    # The player follows an already-open passage. No second credential scan.
    holder.position = (17, 8)
    holder.room_id = "studio"
    assert not game.grids["studio"].rows[8][17].blocks_movement
    assert mission.advance(6500) == Outcome.WON
