import pytest

from patchpanel.core.actor import Actor
from patchpanel.core.detection.observations import ObservationRule, ObservationRules
from patchpanel.core.events import CameraDetected
from patchpanel.core.floors import Building, Campus, Floor, FloorPosition
from patchpanel.core.npc import NPC, Role
from patchpanel.core.security.camera import Camera, CameraState
from patchpanel.core.spatial.grid import Surface, Tile, TileGrid
from patchpanel.core.spatial.lighting import RoomLighting
from patchpanel.core.topology import World
from patchpanel.core.world import Room


@pytest.fixture
def scene() -> tuple[World, Camera]:
    grid = TileGrid(((Tile(Surface.TILE),) * 5,) * 3)
    campus = Campus((Building("west", (Floor(0, ("lab",), grid), Floor(1, ("hall",), grid))),))
    world = World([Room("lab", "Lab"), Room("hall", "Hall")], campus=campus,
                  actors=[Actor("guest", "lab", (3, 1)), Actor("other", "hall", (3, 1))])
    return world, Camera("cam", FloorPosition("west", 0, 0, 1), 0, 60, 4)


def test_new_sightings_feed_suspicion_once_until_reacquired(scene: tuple[World, Camera]) -> None:
    world, camera = scene
    guard = NPC("lee", "hall", (0, 0), role=Role.SECURITY_GUARD)
    rules = ObservationRules({"camera_sighting": ObservationRule(7)})
    bus = world.cabling.events
    rules.monitor_camera(camera.id, guard, bus)
    seen: list[CameraDetected] = []
    bus.subscribe(CameraDetected, seen.append)
    assert camera.scan(world) == camera.scan(world) == ("guest",)
    assert guard.suspicion.score == 7
    assert camera.scan(world, closed_doors={(2, 1)}) == ()
    world.clock.advance()
    camera.scan(world)
    assert seen == [CameraDetected("cam", "guest", "lab", (3, 1), tick) for tick in (0, 1)]
    assert guard.suspicion.score == 14


@pytest.mark.parametrize("state", [CameraState.OFFLINE, CameraState.LOOPED, CameraState.TAMPERED])
def test_nonlive_feeds_do_not_report(scene: tuple[World, Camera], state: CameraState) -> None:
    world, camera = scene
    camera.state = state
    seen: list[CameraDetected] = []
    world.cabling.events.subscribe(CameraDetected, seen.append)
    assert camera.scan(world) == ()
    assert seen == []


def test_scan_uses_current_sweep_lighting_and_occlusion(scene: tuple[World, Camera]) -> None:
    world, camera = scene
    assert not camera.scan(world, opaque_furniture={(1, 1)})
    world.rooms[0].lighting = RoomLighting(0.5)
    assert not camera.scan(world)
    world.rooms[0].lighting = RoomLighting()
    camera.sweep_arc_degrees = 180
    camera.sweep_period_ticks = 4
    assert camera.scan(world) == ("guest",)
    world.clock.advance()
    assert not camera.scan(world)
