from patchpanel.bridge.replay import replay_commands
from patchpanel.bridge.schema import (
    Command, Interact, MoveIntent, OpenDevice, Plug, PortRef as BridgePortRef, TerminalInput,
)
from patchpanel.bridge.terminal import TerminalChannel
from patchpanel.cli.ios.session import IosSession
from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.cli.linux.state import ShellState
from patchpanel.core.actor import Actor, Badge
from patchpanel.core.cabling import EthernetCable
from patchpanel.core.spatial.grid import Surface, Tile, TileGrid
from patchpanel.core.spatial.noise import MovementMode
from patchpanel.core.topology import World
from patchpanel.core.world import Door, NetworkInterface, PatchPanel, PhysicalDevice, Rack, Room, WallJack
from patchpanel.network.switch import Switch


def _chapter_one_world() -> World:
    rooms = [Room("office", "Office"), Room("closet", "Wiring Closet")]
    doors = [Door("d_closet", "office", "closet", locked=True, required_badge_level=1)]
    racks = [Rack("rack1", "closet")]
    jacks = [WallJack("jack1", "office")]
    panels = [PatchPanel("pp1", "rack1", {"p1": "jack1"})]
    devices = [
        PhysicalDevice("sw1", "switch", "closet", rack_id="rack1", interfaces=[NetworkInterface("Gi0/1", 1000)]),
        PhysicalDevice("pc1", "workstation", "office", interfaces=[NetworkInterface("eth0", 1000)]),
    ]
    actors = [Actor("player", "office", (0, 0), inventory=[Badge("b1", 1)])]
    cables = [EthernetCable("c_drop"), EthernetCable("c_patch")]
    return World(
        rooms=rooms,
        doors=doors,
        racks=racks,
        wall_jacks=jacks,
        panels=panels,
        devices=devices,
        actors=actors,
        cables=cables,
    )


def _chapter_one_grids() -> dict[str, TileGrid]:
    tile = Tile(Surface.CARPET)
    grid = TileGrid(((tile, tile, tile), (tile, tile, tile)))
    return {"office": grid, "closet": grid}


def _chapter_one_terminal(world: World) -> TerminalChannel:
    channel = TerminalChannel()
    sw_dev = next(d for d in world.devices if d.id == "sw1")
    channel.register_ios("sw1", IosSession("sw1", switch=Switch(sw_dev)))
    channel.register_linux("pc1", LinuxShell(ShellState("operator", "pc1")))
    return channel


def test_chapter_one_end_to_end_bridge_replay() -> None:
    commands = (
        Command(1, 0, MoveIntent((1.0, 0.0), MovementMode.WALK)),
        Command(1, 1, Plug("c_drop", BridgePortRef("jack1"))),
        Command(1, 2, Plug("c_drop", BridgePortRef("pc1", "eth0"))),
        Command(1, 3, Interact("d_closet")),
        Command(1, 4, Plug("c_patch", BridgePortRef("pp1", "p1"))),
        Command(1, 5, Plug("c_patch", BridgePortRef("sw1", "Gi0/1"))),
        Command(1, 6, OpenDevice("sw1")),
        Command(1, 7, TerminalInput("sw1", "enable")),
        Command(1, 8, TerminalInput("sw1", "show vlan brief")),
    )

    grids = _chapter_one_grids()
    snap_a = replay_commands(_chapter_one_world, commands, grids=grids, terminal_factory=_chapter_one_terminal)
    snap_b = replay_commands(_chapter_one_world, commands, grids=grids, terminal_factory=_chapter_one_terminal)
    assert snap_a == snap_b

    by_key = {(e.kind, e.id): e.fields for e in snap_a.entities}
    assert by_key[("actor", "player")]["room_id"] == "closet"
    assert by_key[("actor", "player")]["position"] == [1, 0]
    assert by_key[("port", "sw1:Gi0/1")]["link_up"] is True
    assert by_key[("port", "pc1:eth0")]["link_up"] is True
