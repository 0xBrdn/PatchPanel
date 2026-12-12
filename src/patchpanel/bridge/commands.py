import math
from collections.abc import Callable, Mapping

from patchpanel.bridge.schema import (
    Command, Interact, MoveIntent, OpenDevice, Plug, PortRef as BridgePortRef, TerminalInput, Unplug,
)
from patchpanel.core.actor import Actor
from patchpanel.core.cabling import EthernetCable, PortRef as CorePortRef
from patchpanel.core.scenario import MapLayout
from patchpanel.core.spatial.grid import TileGrid
from patchpanel.core.topology import World
from patchpanel.core.world import Door, PhysicalDevice


def _quantize_direction(direction: tuple[float, float]) -> tuple[int, int] | None:
    dx, dy = direction
    if not (math.isfinite(dx) and math.isfinite(dy)):
        raise ValueError("Movement direction must be finite")
    if dx == 0.0 and dy == 0.0:
        return None
    if abs(dx) >= abs(dy):
        return (1 if dx > 0 else -1, 0)
    return (0, 1 if dy > 0 else -1)


class CommandDispatcher:
    """Apply validated bridge Command messages to a simulation World."""

    def __init__(
        self,
        world: World,
        *,
        actor_id: str | None = None,
        layout: MapLayout | None = None,
        grids: Mapping[str, TileGrid] | None = None,
        on_open_device: Callable[[PhysicalDevice], None] | None = None,
        on_terminal_input: Callable[[TerminalInput], bool] | None = None,
    ) -> None:
        self._world = world
        self._actor_id = actor_id
        self._layout = layout
        self._grids = dict(grids) if grids is not None else {}
        self._on_open_device = on_open_device
        self._on_terminal_input = on_terminal_input
        self.opened_device_id: str | None = None

    def dispatch(self, command: Command) -> bool:
        """Execute a validated Command action against the World."""
        action = command.action
        if isinstance(action, MoveIntent):
            return self._handle_move_intent(action)
        if isinstance(action, Interact):
            return self._handle_interact(action)
        if isinstance(action, Plug):
            return self._handle_plug(action)
        if isinstance(action, Unplug):
            return self._handle_unplug(action)
        if isinstance(action, OpenDevice):
            return self._handle_open_device(action)
        if isinstance(action, TerminalInput):
            if self._on_terminal_input is None:
                raise ValueError("TerminalInput is not configured")
            return self._on_terminal_input(action)
        raise TypeError(f"Unsupported command action: {type(action).__name__}")

    def _actor(self) -> Actor:
        if self._actor_id is not None:
            for actor in self._world.actors:
                if actor.id == self._actor_id:
                    return actor
            raise ValueError(f"Unknown actor: {self._actor_id}")
        if not self._world.actors:
            raise ValueError("World has no actors")
        return self._world.actors[0]

    def _grid_for_room(self, room_id: str) -> TileGrid | None:
        if room_id in self._grids:
            return self._grids[room_id]
        if self._world.campus is not None:
            for building in self._world.campus.buildings:
                for floor in building.floors:
                    if room_id in floor.room_ids and floor.grid is not None:
                        return floor.grid
        return None

    def _find_door(self, door_id: str) -> Door | None:
        return next((door for door in self._world.doors if door.id == door_id), None)

    def _find_device(self, device_id: str) -> PhysicalDevice | None:
        return next((device for device in self._world.devices if device.id == device_id), None)

    def _find_cable(self, cable_id: str) -> EthernetCable:
        for cable in self._world.cables:
            if cable.id == cable_id:
                return cable
        for cable in self._world.cabling.connected_cables():
            if cable.id == cable_id:
                return cable
        for actor in self._world.actors:
            for item in actor.inventory:
                if isinstance(item, EthernetCable) and item.id == cable_id:
                    return item
        raise ValueError(f"Unknown cable: {cable_id}")

    def _resolve_port(self, port: BridgePortRef) -> CorePortRef:
        core_port = CorePortRef(port.owner_id, port.port_id)
        for device in self._world.devices:
            if device.id == port.owner_id:
                if any(iface.id == port.port_id for iface in device.interfaces):
                    return core_port
                raise ValueError(f"Unknown interface {port.port_id!r} on device {port.owner_id}")
        for jack in self._world.wall_jacks:
            if jack.id == port.owner_id and port.port_id is None:
                return core_port
        for panel in self._world.panels:
            if panel.id == port.owner_id and port.port_id in panel.wall_jack_by_front_port:
                return core_port
        raise ValueError(f"Unknown port: {port.owner_id}:{port.port_id}")

    def _handle_move_intent(self, action: MoveIntent) -> bool:
        actor = self._actor()
        actor.movement_mode = action.mode
        step = _quantize_direction(action.direction)
        if step is None:
            return False
        destination = (actor.position[0] + step[0], actor.position[1] + step[1])
        grid = self._grid_for_room(actor.room_id)
        if grid is not None:
            return actor.step(destination, grid, self._world.cabling.events)
        if actor.in_transit:
            return False
        actor.position = destination
        return True

    def _handle_interact(self, action: Interact) -> bool:
        actor = self._actor()
        door = self._find_door(action.target_id)
        if door is not None:
            arrival = actor.position
            if self._layout and door.id in self._layout.doors:
                dx, dz = self._layout.doors[door.id]
                if max(abs(dx - arrival[0]), abs(dz - arrival[1])) > 2:
                    return False
                other = door.room_b_id if actor.room_id == door.room_a_id else door.room_a_id
                x, z, w, h = self._layout.rooms[other]
                arrival = (max(x+1, min(dx, x+w-2)), max(z+1, min(dz, z+h-2)))
            return actor.move_through(door, arrival, self._world.cabling.events)
        device = self._find_device(action.target_id)
        if device is not None:
            if device.room_id != actor.room_id:
                return False
            device.monitor_on = not device.monitor_on
            return True
        raise ValueError(f"Unknown interact target: {action.target_id}")

    def _handle_plug(self, action: Plug) -> bool:
        cable = self._find_cable(action.cable_id)
        port = self._resolve_port(action.port)
        self._world.cabling.plug(cable, port)
        return True

    def _handle_unplug(self, action: Unplug) -> bool:
        cable = self._find_cable(action.cable_id)
        port = self._resolve_port(action.port)
        self._world.cabling.unplug(cable, port)
        return True

    def _handle_open_device(self, action: OpenDevice) -> bool:
        actor = self._actor()
        device = self._find_device(action.device_id)
        if device is None:
            raise ValueError(f"Unknown device: {action.device_id}")
        if device.room_id != actor.room_id:
            return False
        self.opened_device_id = device.id
        if self._on_open_device is not None:
            self._on_open_device(device)
        return True
