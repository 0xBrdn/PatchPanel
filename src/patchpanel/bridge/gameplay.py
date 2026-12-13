"""Bind the live Godot session to the scenario's existing simulation objects."""
from math import ceil, dist
from pathlib import Path
from typing import ClassVar, Literal

import msgspec

from patchpanel.bridge.schema import Entity, GameAction
from patchpanel.bridge.terminal import TerminalChannel
from patchpanel.cli.ios.session import IosSession
from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.core.actor import Actor
from patchpanel.core.events import PortRef
from patchpanel.core.gadgets import Gadget
from patchpanel.core.gadgets.cloner import RFIDCloner
from patchpanel.core.loader import load_yaml
from patchpanel.core.npc import NPC
from patchpanel.core.sandbox import Sandbox
from patchpanel.core.scenario import MapLayout, load_scenario
from patchpanel.core.spatial.grid import Surface, Tile, TileGrid
from patchpanel.core.topology import World, load_world, restore_world, world_record
from patchpanel.core.world import PhysicalDevice
from patchpanel.network.switch import Switch
from patchpanel.packets.display import frame_summary
from patchpanel.packets.filter import protocol_layers
from patchpanel.runtime.scenario_setup import configure_mission
from patchpanel.runtime.scenario_state import ScenarioState, host_state
from patchpanel.siem.collectors import Collectors
from patchpanel.siem.response import ResponseActions
from patchpanel.siem.rules import RuleEngine
from patchpanel.siem.store import EventStore


def office_layout() -> MapLayout:
    return MapLayout(
        rooms={"office": (2, 4, 16, 12), "closet": (17, 4, 11, 12),
               "plant": (2, 4, 19, 13), "gallery": (3, 4, 22, 11)},
        doors={"closet-door": (17, 10)},
        racks={"rack": (24, 7), "office-rack": (5, 7), "plant-rack": (6, 11), "ops-rack": (21, 7)},
        jacks={"jack": (8, 4), "desk-jack": (4, 15)},
        host_tiles={"desk-pc": (13, 7), "pumps": (16, 8), "dispatch": (7, 8), "weather": (15, 11)},
    )


def _upgrade_office(world: World, template: Path) -> World:
    """Add the tower to pre-lift office slots without resetting desk wiring or the player."""
    if {r.id for r in world.rooms} != {"office", "closet"} or not world.campus or world.campus.elevators:
        return world
    tower = load_world(template)
    if not tower.campus or not tower.campus.elevators:
        return world
    saved, defaults = world_record(world), world_record(tower)
    saved["campus"] = defaults["campus"]
    new_rooms = {r.id for r in tower.rooms} - {r.id for r in world.rooms}
    added_devices = {d.id for d in tower.devices if d.room_id in new_rooms}
    for collection in ("rooms", "racks", "devices"):
        saved[collection].extend(row for row in defaults[collection] if row.get("room_id", row["id"]) in new_rooms)
    saved["cables"].extend(c for c in defaults["cables"]
                           if c["ports"] and all(p["owner_id"] in added_devices for p in c["ports"]))
    return restore_world(saved)


class Gameplay:
    PRESETS: ClassVar[dict[str, tuple[str, str]]] = {
        "perimeter": ("02-vlans-trunks-and-perimeter-acls.yaml", "perimeter.yaml"),
        "datacenter": ("06-ransomware-containment.yaml", "records-center.yaml"),
    }

    def __init__(
        self, path: Path, role: Literal["Blue", "Red"] | None = None, *, sandbox: bool = False,
        preset: str = "small_office", save_dir: Path | None = None, slot: str = "auto",
        exercise: bool = False,
    ):
        self.save_dir = save_dir
        self.sandbox = None
        self.cameras = []
        rules = None
        if sandbox:
            spec = None
            self.layout = office_layout()
            if preset in self.PRESETS:
                # Use the authored topology without starting the campaign timer or scripts.
                scenario, topology = self.PRESETS[preset]
                campaign = path.parent.parent / "campaign"
                self.layout = msgspec.convert(load_yaml(campaign / scenario)["layout"], MapLayout)
                path = campaign / "maps" / topology
            save = self.slot_path(slot) if save_dir else None
            if save and save.is_file():
                self.sandbox = Sandbox.open(path, save)
                if preset == "small_office":
                    self.sandbox.world = _upgrade_office(self.sandbox.world, path)
            else:
                self.sandbox = Sandbox(load_world(path))
            world = self.sandbox.world
        else:
            spec, world, self.cameras, rules = load_scenario(path)
            if role and spec.role and role != spec.role:
                raise ValueError(f"Select the {spec.role} Team for this scenario")
            self.layout = spec.layout or office_layout()
        self.world = world
        if not any(actor.id == "player" for actor in world.actors):
            room = world.rooms[0].id
            x, z, width, depth = self.layout.rooms[room]
            world.actors.append(Actor("player", room, (x + width // 2, z + depth // 2)))
        if self.sandbox:
            self.sandbox.restock()
            if exercise:
                self.sandbox.start_exercise()
        self.services = ScenarioState(world, {d.id: Switch(d) for d in world.devices if d.kind in ("switch", "router")})
        self.briefing = spec.briefing if spec else ""
        self.monitor = configure_mission(self.services, spec, spec.role or role or "Blue") if spec else None
        self.grids = {}
        # Rooms on different levels can share the same x/z coordinates.
        self.obstacles = {room: [] for room in self.layout.rooms}
        for item in (*world.racks, *world.devices):
            location = self.layout.racks.get(item.id) or self.layout.host_tiles.get(item.id)
            if location and item.room_id in self.obstacles:
                self.obstacles[item.room_id].append(location)
        for room, (x, z, w, h) in self.layout.rooms.items():
            fixtures = set(self.obstacles[room])
            floor = Tile(Surface.CARPET)
            wall = Tile(Surface.CONCRETE, blocks_movement=True, blocks_sight=True)
            self.grids[room] = TileGrid(tuple(tuple(
                floor if x < col < x+w-1 and z < row < z+h-1 and (col, row) not in fixtures else wall
                for col in range(x+w)) for row in range(z+h)))
        self.terminal = TerminalChannel()
        if self.monitor and self.monitor.operation:
            self.terminal.team_commands = tuple(self.monitor.operation.commands())
            self.terminal.on_team_command = self._team_command
        self._closed_doors = {self.layout.doors[d.id] for d in world.doors if d.locked}
        self._racks = set(self.layout.racks.values())
        self._records = EventStore()
        self._collectors = Collectors(self._records, lambda: world.clock.sim_time, events=world.cabling.events)
        self._responses = ResponseActions(clock=lambda: world.clock.sim_time)
        self._rules = rules or RuleEngine.baseline()
        self._seen = {}
        self._last_record_count = 0
        self._packet_cache = {}
        self._alerts = []
        self._scanning = False
        self._tick_remainder = 0.0
        self._ms_remainder = 0.0

    def _team_command(self, device: str, words: list[str]) -> str:
        op = self.monitor.operation
        station = op.stations.get(device)
        if not station:
            return "Open a workstation to use the team console"
        if (op.player.in_transit or station.room_id != op.player.room_id
                or dist(op.player.position, self.layout.host_tiles[device]) > 3):
            return "Return to the workstation first"
        self.monitor.advance(0)
        message = op.execute(device, words)
        self.monitor.advance(0)
        return message

    def open_device(self, device: PhysicalDevice) -> None:
        if self.terminal.is_open(device.id):
            self.terminal.open_session(device.id)
            return
        if device.id in self.services.ios_devices:
            switch = self.services.ios_devices[device.id]
            self.terminal.register_ios(device.id, IosSession(device.id, switch=switch, cabling=self.world.cabling,
                                                           clock=self.world.clock))
        else:
            self.terminal.register_linux(device.id, LinuxShell(host_state(self.services, device.id)))
        self.terminal.open_session(device.id)

    def advance(self, seconds: float) -> None:
        self._tick_remainder += seconds
        ticks = int(self._tick_remainder / self.world.clock.tick_seconds)
        self._tick_remainder -= ticks * self.world.clock.tick_seconds
        for _ in range(ticks):
            self.world.clock.advance()
            for camera in self.cameras:
                camera.scan(self.world, closed_doors=self._closed_doors, opaque_furniture=self._racks)
        if self.monitor:
            self._ms_remainder += seconds * 1000
            elapsed = int(self._ms_remainder)
            self._ms_remainder -= elapsed
            self.monitor.advance(elapsed)

    def slot_path(self, slot: str) -> Path:
        if not self.save_dir or slot not in ("auto", "slot1", "slot2", "slot3"):
            raise ValueError("Invalid sandbox slot")
        return self.save_dir / f"{slot}.json"

    def _take_lift(self, target: str) -> str:
        campus = self.world.campus
        actor = next(a for a in self.world.actors if a.id == "player")
        if not campus or actor.in_transit or target == actor.room_id:
            raise ValueError("Lift unavailable")
        for car in campus.elevators:
            stops = {campus.landing_room(p): p for p in car.landings}
            if target not in stops or actor.room_id not in stops:
                continue
            start, end = stops[actor.room_id], stops[target]
            sill = (start.x, start.y)
            if dist(actor.position, sill) > 2.25:
                raise ValueError("Move closer to the lift")
            if any(len(self.world.cabling.ports_for(c)) == 1 for c in self.world.cabling.connected_cables()):
                raise ValueError("Finish patching or disconnect the loose lead before boarding")
            # A single-player car stays on its last landing, also across saves.
            before = actor.position
            actor.position = sill
            events = self.world.cabling.events
            if campus.call_elevator(actor, car, events) and campus.ride_elevator(actor, car, end.floor_number, events):
                return f"{car.id}  /  {next(r.name for r in self.world.rooms if r.id == target)}"
            actor.position = before
            raise ValueError("Car not ready or floor unavailable")
        raise ValueError("Unknown lift destination")

    def game_action(self, action: GameAction) -> str:
        target = action.target_id
        if action.operation == "select_kit":
            if not self.monitor or self.monitor.role != "Red" or not self.monitor.operation:
                raise ValueError("Field kits require a Phantom operation")
            if target not in ("courier", "scout") or not self.monitor.operation.kit_open:
                raise ValueError("Kit unavailable")
            return self.monitor.operation.execute("", ["op", "kit", target])
        if action.operation == "take_lift":
            return self._take_lift(target)
        if action.operation == "save_sandbox":
            if any(actor.in_transit for actor in self.world.actors if actor.id == "player"):
                raise ValueError("Wait until the lift arrives")
            if not self.sandbox:
                raise ValueError("Saving is only available in sandbox mode")
            try:
                self.sandbox.save(self.slot_path(target))
            except OSError as error:
                raise ValueError("Could not write sandbox save") from error
            return f"Saved {target}"
        if self.monitor:
            if self.monitor.role == "Red" and action.operation in {"lock_account", "isolate_host"}:
                raise ValueError("Security response requires a Blue Team assignment")
            if self.monitor.role == "Blue" and action.operation == "use_gadget":
                raise ValueError("Field gadgets require a Red Team assignment")
            if self.monitor.operation and action.operation == "isolate_host":
                raise ValueError("Use soc isolate at a workstation for this incident")
        if action.operation == "lock_account":
            for domain in self.services.domains:
                if domain.name == action.domain and target.casefold() in domain.users:
                    self._responses.disable_account("player", domain, target)
                    return f"Locked {target}"
            raise ValueError("Unknown directory account")
        if action.operation == "isolate_host":
            host = self.services.linux_hosts.get(target)
            if not host or not any(r.host == target and r.source == "edr" for r in self._records.query("")):
                raise ValueError("Select an endpoint report first")
            host.edr.isolate_host()
            for port in host.interfaces:
                self.world.cabling.set_interface_admin_up(PortRef(target, port), False)
            return f"Isolated {target}"
        player = next(a for a in self.world.actors if a.id == "player")
        gadget = next((g for g in player.inventory if isinstance(g, Gadget) and g.id == target), None)
        if isinstance(gadget, RFIDCloner):
            if self._scanning:
                raise ValueError("Scan in progress")
            def progress(ticks: int | None) -> None:
                self._scanning = ticks is not None and ticks < gadget.dwell_ticks
            for actor in self.world.actors:
                if not isinstance(actor, NPC) or player.room_id != actor.room_id:
                    continue
                for badge in actor.badge_ids:
                    for door in self.world.doors:
                        if door.controller and gadget.start(self.world, player, actor, badge,
                                                            door.controller.registry, progress=progress):
                            self._scanning = True
                            return "Scanning exercise badge"
            raise ValueError("No eligible badge in range")
        if not gadget or not self.world.use_gadget(player, gadget):
            raise ValueError("Gadget unavailable")
        return f"Used {target}"

    def _telemetry(self) -> Entity:
        accounts, events, packets = [], [], []
        for domain in self.services.domains:
            for user in domain.users.values():
                accounts.append({"account": user.name, "domain": domain.name,
                                 "state": "locked" if user.locked else "active"})
            history = domain.security_events
            for entry in history[self._seen.get(domain, 0):]:
                self._collectors.collect(entry)
            self._seen[domain] = len(history)
            events.extend({"event": str(int(e.event_id)), "account": e.account} for e in history[-25:])
        # Keep the physical path observed with each capture. Repatching a lead
        # must not relabel old frames, including when a ring buffer wraps.
        current = {}
        for host in self.services.linux_hosts.values():
            for port, capture in host.captures.items():
                if not capture.total_recorded:
                    continue
                stream = f"{host.hostname}/{port}"
                recent = capture.snapshot()[-10:]
                nic, _ = host.interfaces[port]
                wiring = self.world.cabling
                path = None
                for index, entry in enumerate(recent, capture.total_recorded - len(recent) + 1):
                    key = (capture, index)
                    if key in self._packet_cache:
                        current[key] = self._packet_cache[key]
                        continue
                    if path is None:
                        path = []
                        for endpoint in wiring.trace_path(entry.interface)[::2]:
                            if lead := wiring.cable_at(endpoint):
                                path.append((lead.id, wiring.ports_for(lead)[0] == endpoint))
                    frame = entry.frame
                    layers = [name.upper() for name in protocol_layers(frame)]
                    current[key] = {
                        "protocol": {"ETHERNET": "Ethernet", "IPV4": "IPv4"}.get(layers[-1], layers[-1]),
                        "layers": layers, "src": frame.source_mac, "dst": frame.destination_mac,
                        "vlan": frame.vlan_id or 0, "summary": frame_summary(entry)[:200],
                        "capture_index": index, "stream_id": stream,
                        "path": [{"id": lead_id, "forward": forward == (frame.source_mac == nic.mac)}
                                 for lead_id, forward in path],
                    }
        # Preserve frame arrival order rather than starving earlier interfaces.
        self._packet_cache = {key: value for key, value in self._packet_cache.items() if key in current}
        self._packet_cache.update(current)
        packets = list(self._packet_cache.values())
        if self._last_record_count != len(self._records):
            self._last_record_count = len(self._records)
            self._alerts = [{"severity": "alarm", "message": f"{a.rule_id} · {a.trigger.host}",
                             "source_id": a.trigger.host} for a in self._rules.evaluate(self._records)[-15:]]
            self._alerts.extend({"severity": "ok" if r.kind == "host_isolated" else "warn",
                                 "source_id": r.host, "message": f"{r.host} · {r.kind}", "source": r.source,
                                 "isolated": r.host in self.services.linux_hosts and self.services.linux_hosts[r.host].edr.isolated}
                                for r in reversed(self._records.query("")[-24:]))
        return Entity("telemetry", "current", {"accounts": accounts[:32], "events": events[-25:],
                                              "packets": packets[-24:], "alerts": self._alerts})

    def presentation_entities(self) -> list[Entity]:
        entities = [self._telemetry()]
        for camera in self.cameras:
            cone = camera.cone_at(self.world.clock.tick)
            entities.append(Entity("camera", camera.id, {
                "position": list(cone.origin), "heading": cone.facing_degrees,
                "fov": cone.fov_degrees, "range": cone.range_tiles, "state": camera.state.value,
            }))
        if mission := self.mission_entity():
            entities.append(mission)
        return entities

    def mission_entity(self) -> Entity | None:
        m = self.monitor
        if not m:
            return None
        extra = {}
        if op := m.operation:
            extra["operation"] = op.report()
        return Entity("mission", "current", {
            **extra,
            "outcome": m.outcome.value, "seconds_left": ceil(m.remaining_ms / 1000),
            "detection": m.detection.level, "tier": m.detection.tier.value,
            "role": m.role, "alert_fatigue": m.alert_fatigue,
            "briefing": self.briefing,
            "objectives": [
                {"id": obj.id, "completed": m.results[obj.id],
                 "target": next((getattr(obj, key) for key in ("device", "switch", "host") if hasattr(obj, key)), ""),
                 "panel": {"account_locked": "security", "containment_time": "siem",
                           "ad_event": "security"}.get(obj.__struct_config__.tag, "")}
                for obj in m.objectives
            ],
        })
