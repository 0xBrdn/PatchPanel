import pytest

from patchpanel.bridge.commands import CommandDispatcher
from patchpanel.bridge.schema import (
    Command, Interact, MoveIntent, OpenDevice, Plug, PortRef as BridgePortRef, TerminalInput, Unplug,
)
from patchpanel.core.actor import Actor, Badge
from patchpanel.core.cabling import EthernetCable, PortRef as CorePortRef
from patchpanel.core.events import CablePlugged, CableUnplugged, DoorAccessed, FootstepEmitted
from patchpanel.core.spatial.grid import Surface, Tile, TileGrid
from patchpanel.core.spatial.noise import MovementMode
from patchpanel.core.topology import World
from patchpanel.core.world import Door, NetworkInterface, PhysicalDevice, Room, WallJack


def _make_grid(width: int = 4, height: int = 4) -> TileGrid:
    row = tuple(Tile(Surface.TILE) for _ in range(width))
    return TileGrid(tuple(row for _ in range(height)))


def _make_world() -> World:
    return World(
        rooms=[Room("office", "Office"), Room("server_room", "Server Room")],
        doors=[Door("d1", "office", "server_room", locked=True, required_badge_level=1)],
        wall_jacks=[WallJack("jack1", "office")],
        devices=[
            PhysicalDevice(
                "sw1",
                "switch",
                "server_room",
                interfaces=[NetworkInterface("Gi0/1", 1000)],
            ),
            PhysicalDevice(
                "pc1",
                "workstation",
                "office",
                interfaces=[NetworkInterface("eth0", 1000)],
                monitor_on=False,
            ),
        ],
        actors=[Actor("player", "office", (1, 1), inventory=[Badge("b1", 1)])],
        cables=[EthernetCable("c1")],
    )


def test_move_intent_steps_on_grid_and_emits_footstep() -> None:
    world = _make_world()
    events: list[object] = []
    world.cabling.events.subscribe(FootstepEmitted, events.append)
    dispatcher = CommandDispatcher(world, grids={"office": _make_grid()})

    assert dispatcher.dispatch(Command(1, 0, MoveIntent((0.8, 0.2), MovementMode.SNEAK))) is True
    assert world.actors[0].position == (2, 1)
    assert world.actors[0].movement_mode == MovementMode.SNEAK
    assert len(events) == 1

    # Zero vector does not move; non-finite raises.
    assert dispatcher.dispatch(Command(1, 1, MoveIntent((0.0, 0.0)))) is False
    with pytest.raises(ValueError, match="finite"):
        dispatcher.dispatch(Command(1, 2, MoveIntent((float("nan"), 0.0))))


def test_interact_plug_unplug_and_open_device() -> None:
    world = _make_world()
    bus_events: list[object] = []
    world.cabling.events.subscribe(bus_events.append)
    opened: list[str] = []
    dispatcher = CommandDispatcher(world, on_open_device=lambda dev: opened.append(dev.id))

    # Interact with workstation in same room toggles monitor; sw1 in another room is out of reach.
    assert dispatcher.dispatch(Command(1, 0, Interact("pc1"))) is True
    assert world.devices[1].monitor_on is True
    assert dispatcher.dispatch(Command(1, 1, OpenDevice("pc1"))) is True
    assert dispatcher.opened_device_id == "pc1"
    assert opened == ["pc1"]
    assert dispatcher.dispatch(Command(1, 2, OpenDevice("sw1"))) is False

    # Plug and unplug cable on wall jack.
    assert dispatcher.dispatch(Command(1, 3, Plug("c1", BridgePortRef("jack1")))) is True
    assert world.cabling.cable_at(CorePortRef("jack1")) == EthernetCable("c1")
    assert dispatcher.dispatch(Command(1, 4, Unplug("c1", BridgePortRef("jack1")))) is True
    assert world.cabling.cable_at(CorePortRef("jack1")) is None

    # Interact with door moves actor to server_room, allowing OpenDevice("sw1").
    assert dispatcher.dispatch(Command(1, 5, Interact("d1"))) is True
    assert world.actors[0].room_id == "server_room"
    assert dispatcher.dispatch(Command(1, 6, OpenDevice("sw1"))) is True
    assert opened == ["pc1", "sw1"]

    assert any(isinstance(e, CablePlugged) for e in bus_events)
    assert any(isinstance(e, CableUnplugged) for e in bus_events)
    assert any(isinstance(e, DoorAccessed) and e.granted for e in bus_events)


def test_command_dispatcher_rejects_unknown_targets_and_unconfigured_terminal() -> None:
    world = _make_world()
    dispatcher = CommandDispatcher(world)

    with pytest.raises(ValueError, match="Unknown interact target"):
        dispatcher.dispatch(Command(1, 0, Interact("missing")))
    with pytest.raises(ValueError, match="Unknown interface"):
        dispatcher.dispatch(Command(1, 1, Plug("c1", BridgePortRef("sw1", "Gi9/9"))))
    with pytest.raises(ValueError, match="Unknown cable"):
        dispatcher.dispatch(Command(1, 2, Plug("no_cable", BridgePortRef("jack1"))))
    with pytest.raises(ValueError, match="TerminalInput"):
        dispatcher.dispatch(Command(1, 3, TerminalInput("sw1", "show version")))
