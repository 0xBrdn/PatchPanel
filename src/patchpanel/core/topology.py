from dataclasses import asdict, dataclass, field, fields, replace
from pathlib import Path

import msgspec
import yaml

from patchpanel.core.actor import Actor, Badge
from patchpanel.core.gadgets import BlankCard, Gadget, RogueImplant
from patchpanel.core.gadgets.cloner import RFIDCloner
from patchpanel.core.gadgets.jammer import Jammer, RadioInterference
from patchpanel.core.cabling import Cabling, EthernetCable, PortRef, Riser
from patchpanel.core.clock import SimClock
from patchpanel.core.detection.incidents import PhysicalIncidentFeed
from patchpanel.core.detection.suspicion import SuspicionMeter
from patchpanel.core.floors import Building, Campus, ElevatorLayout, Stairs
from patchpanel.core.loader import SchemaError, load_yaml
from patchpanel.core.npc import NPC, BehaviorState, Clothing, Role
from patchpanel.core.npc.manager import NPCManager
from patchpanel.core.spatial.noise import MovementMode
from patchpanel.core.world import Door, PatchPanel, PhysicalDevice, Rack, Room, WallJack


@dataclass
class _Fixtures:
    rooms: list[Room]
    doors: list[Door] = field(default_factory=list)
    racks: list[Rack] = field(default_factory=list)
    wall_jacks: list[WallJack] = field(default_factory=list)
    panels: list[PatchPanel] = field(default_factory=list)
    devices: list[PhysicalDevice] = field(default_factory=list)


@dataclass
class World(_Fixtures):
    actors: list[Actor] = field(default_factory=list)
    cables: list[EthernetCable] = field(default_factory=list)
    campus: Campus | None = field(default=None, kw_only=True)
    risers: tuple[Riser, ...] = field(default=(), kw_only=True)
    clock: SimClock = field(default_factory=SimClock, kw_only=True, compare=False)
    npc_manager: NPCManager | None = field(default=None, init=False, compare=False, repr=False)
    interference: RadioInterference = field(init=False, compare=False, repr=False)
    incidents: PhysicalIncidentFeed = field(init=False, compare=False, repr=False)
    cabling: Cabling = field(init=False, compare=False)

    def __post_init__(self) -> None:
        room_ids = tuple(room.id for room in self.rooms)
        if self.campus is None:
            self.campus = Campus.single_floor(room_ids)
        else:
            assigned = {
                room for building in self.campus.buildings for floor in building.floors for room in floor.room_ids
            }
            if len(room_ids) != len(set(room_ids)) or assigned != set(room_ids):
                raise ValueError("Campus floors must contain each world room exactly once")
        if self.risers:
            floors_by_room = {
                room: (building.id, floor.number)
                for building in self.campus.buildings for floor in building.floors for room in floor.room_ids
            }
            floors_by_jack = {jack.id: floors_by_room.get(jack.room_id) for jack in self.wall_jacks}
            for riser in self.risers:
                start = floors_by_jack.get(riser.jack_a_id)
                end = floors_by_jack.get(riser.jack_b_id)
                if start is None or end is None:
                    raise ValueError(f"Unknown wall jack or room on riser {riser.id}")
                if start[0] != end[0] or start[1] == end[1]:
                    raise ValueError(f"Riser {riser.id} must connect different floors of one building")
        self.cabling = Cabling(
            devices=self.devices, panels=self.panels, wall_jacks=self.wall_jacks, risers=self.risers,
        )
        self.interference = RadioInterference(self.clock)
        self.incidents = PhysicalIncidentFeed(self.clock, self.cabling.events)

    def use_gadget(self, actor: Actor, gadget: Gadget) -> Gadget | None:
        if isinstance(gadget, RFIDCloner):
            return None
        if isinstance(gadget, Jammer):
            if actor.in_transit:
                return None
            origin = self.campus.position_in_room(actor.room_id, *actor.position)
            remaining = actor.use_gadget(gadget, self.cabling.events)
            if remaining is not None:
                self.interference.activate(origin, gadget)
            return remaining
        return actor.use_gadget(gadget, self.cabling.events)


@dataclass
class _CableRecord:
    id: str
    ports: list[PortRef] = field(default_factory=list)


_ITEM_TYPES = {"badge": Badge, "cable": EthernetCable, "implant": RogueImplant, "gadget": Gadget, "jammer": Jammer,
               "rfid_cloner": RFIDCloner, "blank_card": BlankCard}
_ITEM_TAGS = {cls: tag for tag, cls in _ITEM_TYPES.items()}


@dataclass
class _ActorRecord:
    id: str
    room_id: str
    position: tuple[int, int]
    inventory: list[dict[str, object]] = field(default_factory=list)
    movement_mode: MovementMode = MovementMode.WALK
    role: Role | None = None
    clothing: Clothing | None = None
    state: BehaviorState | None = None
    suspicion: SuspicionMeter | None = None

    def actor(self) -> Actor:
        if self.role is not None:
            actor = NPC(self.id, self.room_id, self.position, movement_mode=self.movement_mode,
                        role=self.role, clothing=self.clothing or Clothing(), state=self.state or BehaviorState.IDLE,
                        suspicion=self.suspicion or SuspicionMeter())
        elif self.suspicion is not None:
            raise ValueError(f"Suspicion requires an NPC role on actor {self.id}")
        elif self.state is not None:
            raise ValueError(f"Behavior state requires an NPC role on actor {self.id}")
        elif self.clothing is not None:
            raise ValueError(f"Clothing requires an NPC role on actor {self.id}")
        else:
            actor = Actor(self.id, self.room_id, self.position, movement_mode=self.movement_mode)
        for record in self.inventory:
            tag = record.get("type")
            if not isinstance(tag, str) or tag not in _ITEM_TYPES:
                raise ValueError(f"Unknown inventory item type on actor {self.id}: {tag}")
            actor.inventory.append(msgspec.convert(record, _ITEM_TYPES[tag]))
        return actor


def configure_npc_population(world: World, settings: dict[str, object], path: Path) -> None:
    try:
        cap = msgspec.convert(settings.get("npc_population_cap", 30), int)
        records = msgspec.convert(settings.get("npcs", []), list[_ActorRecord])
        manager = NPCManager(world, cap)
        npcs = []
        for record in records:
            npc = record.actor()
            if not isinstance(npc, NPC):
                raise ValueError(f"Scenario NPC {record.id} requires a role")
            npcs.append(npc)
        manager.spawn(npcs)
        world.npc_manager = manager
    except ValueError as error:
        raise SchemaError(f"{path}: {error}") from error


@dataclass
class _CampusRecord:
    buildings: tuple[Building, ...]
    stairs: tuple[Stairs, ...] = ()
    elevators: tuple[ElevatorLayout, ...] = ()

    def build(self, clock: SimClock, doors: list[Door]) -> Campus:
        by_id = {door.id: door for door in doors}

        def shared(door: Door | None) -> Door | None:
            if door is None:
                return None
            existing = by_id.setdefault(door.id, door)
            if existing != door:
                raise ValueError(f"Conflicting definitions for door {door.id}")
            return existing

        buildings = tuple(
            replace(building, fences=tuple(replace(fence, gate=shared(fence.gate)) for fence in building.fences))
            for building in self.buildings
        )
        stairs = tuple(replace(stair, door=shared(stair.door)) for stair in self.stairs)
        campus = Campus(buildings, stairs, tuple(layout.build(clock) for layout in self.elevators))
        landings = [p for stair in stairs for p in (stair.start, stair.end)]
        landings.extend(p for car in campus.elevators for p in car.landings)
        for landing in landings:
            if landing.room_id is not None and campus.landing_room(landing) is None:
                raise ValueError(f"Unknown room for connector landing: {landing}")
        return campus


@dataclass
class _Topology(_Fixtures):
    campus: _CampusRecord | None = None
    risers: tuple[Riser, ...] = ()
    actors: list[_ActorRecord] = field(default_factory=list)
    cables: list[_CableRecord] = field(default_factory=list)


def _unique(values: list[str], category: str) -> set[str]:
    result = set(values)
    if len(result) != len(values):
        raise ValueError(f"Duplicate {category} ID")
    return result


def _validate_references(data: _Topology) -> set[PortRef]:
    rooms = _unique([room.id for room in data.rooms], "room")
    racks = _unique([rack.id for rack in data.racks], "rack")
    jacks = {jack.id for jack in data.wall_jacks}
    _unique([owner.id for owner in [*data.devices, *data.panels, *data.wall_jacks]], "port owner")
    _unique([door.id for door in data.doors], "door")
    _unique([actor.id for actor in data.actors], "actor")
    _unique([cable.id for cable in data.cables], "cable")

    used_rooms = {obj.room_id for obj in [*data.racks, *data.wall_jacks, *data.devices, *data.actors]}
    for door in data.doors:
        used_rooms.update((door.room_a_id, door.room_b_id))
    if missing := used_rooms - rooms:
        raise ValueError(f"Unknown rooms: {sorted(missing)}")

    ports = {PortRef(jack) for jack in jacks}
    for panel in data.panels:
        if panel.rack_id not in racks:
            raise ValueError(f"Unknown rack on panel {panel.id}: {panel.rack_id}")
        for front, jack in panel.wall_jack_by_front_port.items():
            if jack is not None and jack not in jacks:
                raise ValueError(f"Unknown wall jack on panel {panel.id}: {jack}")
            ports.add(PortRef(panel.id, front))
    for device in data.devices:
        if device.rack_id is not None and device.rack_id not in racks:
            raise ValueError(f"Unknown rack on device {device.id}: {device.rack_id}")
        names = _unique([interface.id for interface in device.interfaces], f"{device.id} interface")
        ports.update(PortRef(device.id, name) for name in names)
    return ports


def load_world(path: Path, *, clock: SimClock | None = None) -> World:
    raw = load_yaml(path)
    try:
        return restore_world(raw, clock=clock)
    except ValueError as error:
        raise SchemaError(f"{path}: {error}") from error


def restore_world(raw: dict[str, object], *, clock: SimClock | None = None) -> World:
    if unknown := raw.keys() - {f.name for f in fields(_Topology)}:
        raise ValueError(f"Unknown topology sections: {sorted(unknown)}")
    data = msgspec.convert(raw, _Topology)
    ports = _validate_references(data)
    clock = clock if clock is not None else SimClock()
    world = World(
        data.rooms, data.doors, data.racks, data.wall_jacks, data.panels, data.devices,
        actors=[record.actor() for record in data.actors],
        campus=data.campus.build(clock, data.doors) if data.campus else None, risers=data.risers, clock=clock,
    )
    for record in data.cables:
        cable = EthernetCable(record.id)
        world.cables.append(cable)
        for port in record.ports:
            if port not in ports:
                raise ValueError(f"Unknown port on cable {record.id}: {port}")
            world.cabling.plug(cable, port)
    return world


def world_record(world: World) -> dict[str, object]:
    campus = world.campus
    assert campus is not None
    layout = _CampusRecord(campus.buildings, campus.stairs, tuple(car.layout() for car in campus.elevators))
    data: dict[str, object] = {
        "campus": msgspec.to_builtins(layout),
        "risers": msgspec.to_builtins(world.risers),
    }
    data.update({
        f.name: [asdict(item) for item in getattr(world, f.name)]
        for f in fields(_Fixtures)
    })
    data["actors"] = [
        {
            **msgspec.to_builtins(actor),
            "inventory": [{"type": _ITEM_TAGS[type(item)], **asdict(item)} for item in actor.inventory],
        }
        for actor in world.actors
    ]
    cables = dict.fromkeys([*world.cables, *world.cabling.connected_cables()])
    data["cables"] = [
        {"id": cable.id, "ports": [asdict(port) for port in world.cabling.ports_for(cable)]}
        for cable in cables
    ]
    return data


def save_world(world: World, path: Path) -> None:
    path.write_text(yaml.safe_dump({"schema_version": 2, **world_record(world)}, sort_keys=False), encoding="utf-8")
