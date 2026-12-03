from patchpanel.core.actor import Actor, Badge
from patchpanel.core.floors import Building, Campus, Floor, FloorPosition
from patchpanel.core.gadgets.jammer import AccessPoint, Jammer
from patchpanel.core.security.badges import CredentialRegistry, DoorController
from patchpanel.core.security.camera import Camera
from patchpanel.core.spatial.grid import Surface, Tile, TileGrid
from patchpanel.core.topology import World
from patchpanel.core.world import Door, Room
from patchpanel.packets.frame import EthernetFrame, L2Payload


def test_local_outage_expires_without_changing_device_configuration() -> None:
    grid = TileGrid(((Tile(Surface.TILE),) * 6,) * 5)
    campus = Campus((Building("west", (Floor(0, ("hall", "lab"), grid),)),))
    jammer = Jammer("unit", uses=1, radius_tiles=5, duration_ticks=2)
    badge = Badge("staff", 1)
    actor = Actor("player", "hall", (0, 0), [jammer, badge])
    world = World([Room("hall", "Hall"), Room("lab", "Lab")], actors=[actor], campus=campus)
    edge = FloorPosition("west", 0, 3, 4)
    door = Door("gate", "hall", "lab", True)
    registry = CredentialRegistry()
    registry.register(badge)
    reader = DoorController(door, registry, world.clock, position=edge, interference=world.interference)
    ap = AccessPoint("ap", edge, world.interference)
    frame = EthernetFrame("02:00:00:00:00:01", "02:00:00:00:00:02", 0x0800, L2Payload())
    camera = Camera("cam", edge, 0, 360, 6, wireless=True)
    wired = Camera("wired", edge, 0, 360, 6)
    assert camera.scan(world) == ("player",)
    remaining = world.use_gadget(actor, jammer)
    assert remaining is not None and remaining.uses == 0
    assert world.use_gadget(actor, remaining) is None
    for _ in range(2):
        assert ap.forward(frame) is None
        assert not actor.move_through(door, (1, 0), world.cabling.events)
        assert reader.access_log[-1].reason == "Reader offline"
        assert not camera.scan(world)
        assert wired.scan(world) == ("player",)
        world.clock.advance()
    assert ap.forward(frame) is frame
    assert camera.scan(world) == ("player",)
    assert actor.move_through(door, (1, 0), world.cabling.events)


def test_overlapping_zones_expire_independently_on_the_same_floor() -> None:
    world = World([])
    origin = FloorPosition("west", 0, 0, 0)
    for duration in (1, 3):
        world.interference.activate(origin, Jammer("unit", radius_tiles=1, duration_ticks=duration))
    world.clock.advance()
    assert world.interference.affects(FloorPosition("west", 0, 1, 0))
    assert not world.interference.affects(FloorPosition("west", 0, 1, 1))
    assert not world.interference.affects(FloorPosition("west", 1, 0, 0))
    assert not world.interference.affects(FloorPosition("east", 0, 0, 0))
    world.clock.advance()
    world.clock.advance()
    assert not world.interference.affects(origin)
