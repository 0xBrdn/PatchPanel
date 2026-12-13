import argparse
import sys
from dataclasses import fields
from ipaddress import IPv4Interface
from pathlib import Path, PureWindowsPath
from typing import Annotated, Literal

import msgspec

from patchpanel.cli.linux.state import JournalEntry, Service
from patchpanel.core.actor import Actor, Badge, RogueImplant
from patchpanel.core.cabling import EthernetCable
from patchpanel.core.cues import Cue, validate_cues
from patchpanel.core.events import PortRef
from patchpanel.core.floors import FloorPosition
from patchpanel.core.gadgets import Gadget
from patchpanel.core.gadgets.cloner import RFIDCloner
from patchpanel.core.gadgets.jammer import Jammer
from patchpanel.core.loader import SchemaError, load_yaml
from patchpanel.core.mission import Assignment, MissionObjective
from patchpanel.core.npc import NPC
from patchpanel.core.operations import OperationRules
from patchpanel.core.security.badges import CredentialRegistry, DoorController
from patchpanel.core.security.camera import Camera
from patchpanel.core.topology import World, configure_npc_population, load_world
from patchpanel.core.world import (
    Door,
    NetworkInterface,
    PhysicalDevice,
    Rack,
    Room,
    WallJack,
)
from patchpanel.network.host import SupplicantConfig
from patchpanel.siem.replay import TelemetryReplay
from patchpanel.siem.rules import RuleEngine


class MapLayout(msgspec.Struct, forbid_unknown_fields=True):
    rooms: dict[str, tuple[int, int, int, int]]
    racks: dict[str, tuple[int, int]]
    jacks: dict[str, tuple[int, int]]
    doors: dict[str, tuple[int, int]] = msgspec.field(default_factory=dict)
    break_fixtures: dict[str, dict[Literal["coffee_machine", "vending_machine"], tuple[int, int]]] = msgspec.field(default_factory=dict)
    host_tiles: dict[str, tuple[int, int]] = msgspec.field(default_factory=dict)


class IncidentSettings(msgspec.Struct, forbid_unknown_fields=True):
    domain: str
    privileged_group: str
    account: str
    source: PortRef
    observer: PortRef


class NacSettings(msgspec.Struct, forbid_unknown_fields=True):
    domain: str
    users: dict[str, str]
    secret: str
    switches: list[str]
    user_vlans: dict[str, int]
    supplicants: dict[str, dict[str, SupplicantConfig]]
    mac_whitelist: list[str] = msgspec.field(default_factory=list)


def office_world() -> World:
    return World(
        rooms=[Room("office", "Office"), Room("closet", "Network closet")],
        doors=[Door("closet-door", "office", "closet", locked=True)],
        racks=[Rack("rack", "closet"), Rack("office-rack", "office")],
        wall_jacks=[WallJack("jack", "office"), WallJack("desk-jack", "office")],
        actors=[Actor("player", "office", (10, 10), [EthernetCable("patch-lead"), Badge("staff", 1), RogueImplant("implant")])],
        devices=[
            PhysicalDevice("switch", "switch", "closet", "rack", [NetworkInterface("Gi0/1", 1000)]),
            PhysicalDevice("router", "router", "office", "office-rack", [NetworkInterface("Gi0/0", 1000)]),
            PhysicalDevice("desk-pc", "workstation", "office", interfaces=[
                NetworkInterface("eth0", 1000, "02:00:00:00:00:10"),
            ]),
        ],
    )


class CameraSpec(msgspec.Struct, forbid_unknown_fields=True):
    id: str
    position: FloorPosition
    facing_degrees: float
    fov_degrees: float
    range_tiles: float
    sweep_arc_degrees: float = 0
    sweep_period_ticks: int = 120
    wireless: bool = False


class DirectoryReplay(msgspec.Struct, forbid_unknown_fields=True):
    terminal: PortRef
    peer: PortRef
    domain: str
    observations: tuple[str, ...]


class StaffCrossing(msgspec.Struct, forbid_unknown_fields=True):
    npc: str
    door: str
    arrival: tuple[int, int]
    interval_ticks: Annotated[int, msgspec.Meta(gt=0)]

    def start(self, world: World) -> None:
        npc = next((a for a in world.actors if a.id == self.npc and isinstance(a, NPC)), None)
        door = next((d for d in world.doors if d.id == self.door), None)
        if npc is None or door is None or npc.room_id not in (door.room_a_id, door.room_b_id):
            raise ValueError("Staff crossing requires an NPC at a connected room")
        origin, entrance = npc.room_id, npc.position
        registry = CredentialRegistry()
        for actor in world.actors:
            for item in actor.inventory:
                if isinstance(item, Badge):
                    registry.register(item)
        DoorController(door, registry, world.clock)

        def cross() -> None:
            destination = self.arrival if npc.room_id == origin else entrance
            npc.move_through(door, destination, world.cabling.events)
            world.clock.schedule(self.interval_ticks, cross)

        world.clock.schedule(self.interval_ticks, cross)


class ScenarioSpec(msgspec.Struct, forbid_unknown_fields=True, kw_only=True):
    duration_ms: Annotated[int, msgspec.Meta(gt=0)] = 600_000
    objectives: tuple[MissionObjective, ...]
    optional_objectives: tuple[MissionObjective, ...] = ()
    role: Literal["Red", "Blue"] | None = None
    briefing: str = ""
    plain_goal: str = ""
    concept_chips: tuple[str, ...] = ()
    estimated_minutes: Annotated[int, msgspec.Meta(ge=0)] = 0
    detection_limit: Annotated[int, msgspec.Meta(gt=0)] = 100
    topology: str | None = None
    layout: MapLayout | None = None
    layout_path: str | None = None
    operation: OperationRules | None = None
    npcs: list[dict[str, object]] = msgspec.field(default_factory=list)
    npc_population_cap: int = 30
    cameras: tuple[CameraSpec, ...] = ()
    staff_crossing: StaffCrossing | None = None
    gadgets: dict[str, list[dict[str, object]]] = msgspec.field(default_factory=dict)
    siem_rules: str | None = None
    adversary_playbooks: tuple[str, ...] = ()
    audio_overrides: tuple[Cue, ...] = ()
    nac: NacSettings | None = None
    incident: IncidentSettings | None = None
    directory_replay: DirectoryReplay | None = None
    initial_ios: dict[str, list[str]] = msgspec.field(default_factory=dict)
    host_addresses: dict[str, dict[str, str]] = msgspec.field(default_factory=dict)
    journal: dict[str, list[JournalEntry]] = msgspec.field(default_factory=dict)
    services: dict[str, dict[str, Service]] = msgspec.field(default_factory=dict)
    onboarding: dict[str, object] | None = None
    coach_hints: tuple[object, ...] = ()
    layout_addon: dict[str, object] = msgspec.field(default_factory=dict)
    schema_version: int = 0


def _scenario_reference(path: Path, reference: str) -> Path:
    folder = path.absolute().parent
    root = folder.parent if folder.name in {"campaign", "skirmish"} and folder.parent.name == "scenarios" else folder
    if not reference or PureWindowsPath(reference).anchor or "\\" in reference or "\x00" in reference:
        raise ValueError(f"Expected a relative scenario reference: {reference!r}")
    try:
        target = (folder / reference).resolve()
    except RuntimeError as error:
        raise ValueError(f"Cannot resolve scenario reference: {reference!r}") from error
    if not target.is_relative_to(root.resolve()):
        raise ValueError(f"Scenario reference outside {root}: {reference!r}")
    return target


def load_scenario(path: Path) -> tuple[ScenarioSpec, World, list[Camera], RuleEngine | None]:
    try:
        data = load_yaml(path)
        spec = msgspec.convert(data, ScenarioSpec)
        if not spec.objectives or len({o.id for o in spec.objectives}) != len(spec.objectives):
            raise ValueError("Expected nonempty objectives with unique IDs")
        if spec.layout_path:
            if spec.layout:
                raise ValueError("Supply only one layout source")
            spec.layout = msgspec.convert(load_yaml(_scenario_reference(path, spec.layout_path)), MapLayout)
        if (spec.topology is None) != (spec.layout is None):
            raise ValueError("Topology and layout must be supplied together")
        world = load_world(_scenario_reference(path, spec.topology)) if spec.topology else office_world()
        if spec.layout:
            for name, fixtures in (("rooms", world.rooms), ("doors", world.doors), ("racks", world.racks),
                                   ("jacks", world.wall_jacks)):
                if set(getattr(spec.layout, name)) != {item.id for item in fixtures}:
                    raise ValueError(f"Layout {name} must match the topology")
        devices = {device.id: device for device in world.devices}
        if spec.operation:
            if not spec.layout or not spec.role:
                raise ValueError("Operations require a team and layout")
            for room, tiles in spec.operation.tiles.items():
                x, z, width, depth = spec.layout.rooms[room]
                if not all(x < i < x + width - 1 and z < j < z + depth - 1 for i, j in tiles):
                    raise ValueError("Signal tiles must be inside the room")
            spec.operation.validate(spec.role, spec.objectives, {
                name for name, device in devices.items() if name in spec.layout.host_tiles
                and device.kind == "workstation" and device.interfaces
            })
        elif any(isinstance(o, Assignment) for o in spec.objectives):
            raise ValueError("Assignments require operation rules")
        if replay := spec.directory_replay:
            ports = {PortRef(d.id, p.id) for d in world.devices for p in d.interfaces}
            if replay.terminal == replay.peer or not {replay.terminal, replay.peer} <= ports:
                raise ValueError("Directory replay requires two distinct device ports")
            if not replay.observations or not replay.domain.strip():
                raise ValueError("Directory replay requires a domain and recorded observations")
        hosts = set(spec.journal) | set(spec.services) | set(spec.host_addresses)
        if unknown := hosts - devices.keys():
            raise ValueError(f"Unknown scenario hosts: {sorted(unknown)}")
        for host, addresses in spec.host_addresses.items():
            interfaces = {port.id for port in devices[host].interfaces if port.mac_address is not None}
            for port, cidr in addresses.items():
                if port not in interfaces:
                    raise ValueError(f"Unknown addressable interface: {host}/{port}")
                IPv4Interface(cidr)
        if "npcs" in data or "npc_population_cap" in data:
            configure_npc_population(world, data, path)
        if spec.staff_crossing:
            spec.staff_crossing.start(world)
        actors = {a.id: a for a in world.actors}
        for owner, items in spec.gadgets.items():
            if owner not in actors:
                raise ValueError(f"Unknown gadget owner: {owner}")
            for item in items:
                tag = item.get("type")
                kinds = {"gadget": Gadget, "implant": RogueImplant, "jammer": Jammer, "rfid_cloner": RFIDCloner}
                if not isinstance(tag, str) or tag not in kinds:
                    raise ValueError(f"Unknown gadget type for {owner}: {tag}")
                kind = kinds[tag]
                if extra := item.keys() - {"type", *(field.name for field in fields(kind))}:
                    raise ValueError(f"Unknown {tag} fields: {sorted(extra)}")
                actors[owner].inventory.append(msgspec.convert(item, kind))
        cameras = []
        floors = {(b.id, f.number) for b in world.campus.buildings for f in b.floors}
        for camera in spec.cameras:
            if (camera.position.building_id, camera.position.floor_number) not in floors:
                raise ValueError(f"Unknown camera floor: {camera.id}")
            cameras.append(Camera(**msgspec.structs.asdict(camera)))
        if len({c.id for c in cameras}) != len(cameras):
            raise ValueError("Duplicate camera ID")
        rules = RuleEngine.from_yaml(_scenario_reference(path, spec.siem_rules)) if spec.siem_rules else None
        validate_cues(spec.audio_overrides)
        for reference in spec.adversary_playbooks:
            TelemetryReplay.from_yaml(_scenario_reference(path, reference)).start(world.clock, world.cabling.events)
        return spec, world, cameras, rules
    except (ValueError, KeyError, TypeError, OSError) as error:
        raise SchemaError(f"{path}: {error}") from error


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate PatchPanel scenario files")
    parser.add_argument("scenarios", type=Path, nargs="+")
    failed = False
    for path in parser.parse_args(argv).scenarios:
        try:
            load_scenario(path)
        except SchemaError as error:
            print(error, file=sys.stderr)
            failed = True
        else:
            print(f"{path}: valid")
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
