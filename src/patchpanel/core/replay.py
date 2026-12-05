from dataclasses import dataclass
from enum import StrEnum

from patchpanel.core.detection.observations import ObservationRule, ObservationRules
from patchpanel.core.detection.radio import WitnessRadio
from patchpanel.core.events import AlertRaised
from patchpanel.core.gadgets.workstation import Workstation
from patchpanel.core.mission import MissionState, ReachLocation
from patchpanel.core.mission_monitor import MissionMonitor
from patchpanel.core.npc import NPC, BehaviorState, Role
from patchpanel.core.npc.routines import Patrol, Waypoint
from patchpanel.core.rng import RandomStreams
from patchpanel.core.scenario import office_world
from patchpanel.core.security.badges import CredentialRegistry, DoorController
from patchpanel.core.spatial.grid import Position, Surface, Tile, TileGrid
from patchpanel.siem.collectors import Collectors
from patchpanel.siem.correlation import Incident, correlate
from patchpanel.siem.rules import Detection, RuleEngine
from patchpanel.siem.store import EventStore, Record


class Action(StrEnum):
    SCAN_BADGE = "scan_badge"
    INSERT_USB = "insert_usb"


@dataclass(frozen=True)
class ReplayInput:
    tick: int
    action: Action


@dataclass(frozen=True)
class ReplayFrame:
    position: Position
    behavior: BehaviorState
    suspicion: float
    detection_level: int


@dataclass(frozen=True)
class ReplayResult:
    frames: tuple[ReplayFrame, ...]
    alerts: tuple[AlertRaised, ...]
    records: tuple[Record, ...]
    detections: tuple[Detection, ...]
    incidents: tuple[Incident, ...]


def replay(seed: int, inputs: tuple[ReplayInput, ...], *, ticks: int) -> ReplayResult:
    """Replay the office exercise. Tick one follows setup; same-tick inputs retain log order."""
    if type(ticks) is not int or ticks < 0:
        raise ValueError("Replay duration must be a nonnegative tick count")
    previous = 0
    for entry in inputs:
        if type(entry.tick) is not int or not 1 <= entry.tick <= ticks or entry.tick < previous:
            raise ValueError("Input ticks must be ordered and within the replay")
        Action(entry.action)
        previous = entry.tick

    world = office_world()
    clock, events = world.clock, world.cabling.events
    guard = NPC("guard", "office", (1, 1), role=Role.SECURITY_GUARD)
    world.actors.append(guard)
    patrol = Patrol(guard, (Waypoint((0, 0), alternatives=((2, 0), (0, 2))), Waypoint((2, 2))),
                    RandomStreams(seed).stream("guard"))
    grid = TileGrid(((Tile(Surface.CARPET),) * 3,) * 3)
    monitor = MissionMonitor((ReachLocation("Enter closet", "closet"),), MissionState(world),
                             role="Red", duration_ms=1 + round(ticks * clock.tick_seconds * 1000))
    reader = DoorController(world.doors[0], CredentialRegistry(), clock)
    station = Workstation("desk-pc")
    rules = ObservationRules({"unknown_usb": ObservationRule(40)})
    radio = WitnessRadio(clock, events, delay_ticks=2)
    store = EventStore()
    Collectors(store, lambda: clock.sim_time, events=events)
    alerts: list[AlertRaised] = []
    events.subscribe(AlertRaised, alerts.append)

    pending = iter(inputs)
    entry = next(pending, None)
    frames = []
    for _ in range(ticks):
        clock.advance()
        while entry is not None and entry.tick == clock.tick:
            if entry.action == Action.SCAN_BADGE:
                reader.scan(("visitor",), "office", events)
            else:
                station.simulate_payload("", device_id="unknown-usb", port_id="usb0", clock=clock, events=events)
                rules.observe(guard, "unknown_usb", radio=radio)
            entry = next(pending, None)
        patrol.advance(grid, events)
        elapsed_ms = round(clock.sim_time * 1000) - round((clock.tick - 1) * clock.tick_seconds * 1000)
        monitor.advance(elapsed_ms)
        frames.append(ReplayFrame(guard.position, guard.state, guard.suspicion.score, monitor.detection.level))

    detections = RuleEngine.baseline().evaluate(store)
    rooms = {device.id: device.room_id for device in world.devices}
    def incident_room(record: Record) -> str:
        side = record.fields.get("from_room")
        return side if isinstance(side, str) else rooms.get(record.host, record.host)

    incidents = correlate(detections, entity_for=incident_room)
    return ReplayResult(tuple(frames), tuple(alerts), tuple(store.query()), tuple(detections), tuple(incidents))
