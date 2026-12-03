import pytest

from patchpanel.core.actor import Actor
from patchpanel.core.events import CameraDetected
from patchpanel.core.floors import Building, Campus, Floor, FloorPosition
from patchpanel.core.security.camera import Camera, CameraState
from patchpanel.core.spatial.grid import Surface, Tile, TileGrid
from patchpanel.core.topology import World
from patchpanel.core.world import Room


def test_timeline_filters_retained_sightings_and_expires_while_offline() -> None:
    grid = TileGrid(((Tile(Surface.TILE),) * 4,))
    campus = Campus((Building("west", (Floor(0, ("lab",), grid),)),))
    lee, kim = Actor("lee", "lab", (1, 0)), Actor("kim", "lab", (2, 0))
    world = World([Room("lab", "Lab")], campus=campus, actors=[lee, kim])
    camera = Camera("cam", FloorPosition("west", 0, 0, 0), 0, 90, 4, retention_ticks=3)
    clock = world.clock
    camera.scan(world)
    camera.scan(world)
    first = camera.timeline(clock)
    assert first == (CameraDetected("cam", "lee", "lab", (1, 0), 0), CameraDetected("cam", "kim", "lab", (2, 0), 0))
    clock.advance()
    camera.scan(world, closed_doors={(2, 0)})
    kim.position = (3, 0)
    clock.advance()
    camera.scan(world)
    last = CameraDetected("cam", "kim", "lab", (3, 0), 2)
    assert camera.timeline(clock, start_tick=2) == (last,)
    assert camera.timeline(clock, actor_id="kim", end_tick=2) == (first[1],)
    assert camera.timeline(clock) == (*first, last)
    camera.state = CameraState.OFFLINE
    clock.advance()
    assert camera.timeline(clock) == (last,)
    clock.advance()
    clock.advance()
    assert camera.timeline(clock) == ()


@pytest.mark.parametrize("retention", [0, -1])
def test_retention_requires_positive_ticks(retention: int) -> None:
    with pytest.raises(ValueError, match="retention"):
        Camera("cam", FloorPosition("west", 0, 0, 0), 0, 90, 4, retention_ticks=retention)
