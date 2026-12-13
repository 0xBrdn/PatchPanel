"""Role-specific mission rules. All actions run on the simulation clock and world."""
from __future__ import annotations

from dataclasses import dataclass
from math import ceil
from typing import TYPE_CHECKING, Annotated

import msgspec

from patchpanel.cli.linux.state import JournalEntry
from patchpanel.core.events import FootstepEmitted, PortRef
from patchpanel.core.mission import Assignment, MissionObjective
from patchpanel.core.spatial.noise import MovementMode

if TYPE_CHECKING:
    from patchpanel.core.mission_monitor import MissionMonitor


class OperationRules(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    spread_seconds: Annotated[int, msgspec.Meta(ge=1)] = 60
    start_heat: Annotated[int, msgspec.Meta(ge=0, lt=100)] = 0
    heat_limit: Annotated[int, msgspec.Meta(gt=0, le=100)] = 100
    bonus_target: str = ""
    failed_at_start: tuple[str, ...] = ()
    # Each marked tile is a fictional game obstacle in a particular room.
    tiles: dict[str, tuple[tuple[int, int], ...]] = msgspec.field(default_factory=dict)

    def validate(self, role: str, objectives: tuple[MissionObjective, ...], stations: set[str]) -> None:
        if not all(isinstance(o, Assignment) and o.host in stations for o in objectives):
            raise ValueError("Operations require assignments at known workstations")
        if role == "Blue":
            faults = {o.host for o in objectives if o.action != "dismiss"}
            if not set(self.failed_at_start) <= faults or self.tiles:
                raise ValueError("Invalid initial outage or field tiles for Sentinel")
            if len({o.host for o in objectives}) != len(objectives) or any(
                o.action not in {"patch", "restore", "dismiss"} or not o.evidence for o in objectives
            ):
                raise ValueError("Each Sentinel report needs a unique host, diagnosis and evidence")
        elif (objectives[-1].action != "extract" or self.bonus_target not in stations
              or self.start_heat >= self.heat_limit
              or any(o.action not in {"access", "collect", "relay"} for o in objectives[:-1])):
            raise ValueError("Phantom requires a valid route, stamp and extraction")


@dataclass
class Ticket:
    task: Assignment
    inspected: bool = False
    isolated: bool = False
    repaired: bool = False
    ready_ms: int = 0
    failed: bool = False


class Operation:
    """Sentinel tickets are independent. Phantom checkpoints form an ordered route."""

    def __init__(self, monitor: MissionMonitor, rules: OperationRules, duration_ms: int):
        self.monitor = monitor
        self.rules = rules
        self.duration_ms = duration_ms
        self.blue = monitor.role == "Blue"
        self.prefix = "soc" if self.blue else "op"
        self.track = "Sentinel" if self.blue else "Phantom"
        self.world = monitor.state.world
        self.player = next(a for a in self.world.actors if a.id == "player")
        self.tasks = tuple(o for o in monitor.objectives if isinstance(o, Assignment))
        self.done = monitor.state.assignments
        self.stations = {d.id: d for d in self.world.devices if d.kind == "workstation" and d.interfaces}
        self.tickets = {o.host: Ticket(o) for o in self.tasks} if self.blue else {}
        self.visited = {self.player.room_id}
        self.log: list[str] = []
        self.elapsed = self.downtime = self.blackout = self.errors = 0
        self.interval = rules.spread_seconds * 1000
        self.spread_at = self.interval
        self.bonus = False
        self.kit = "standard"
        self.charges = 2
        self.spent = 0
        self.steps = 0
        if self.blue:
            for host, ticket in self.tickets.items():
                self.monitor.state.hosts[host].journal.append(JournalEntry("tower.service", ticket.task.evidence))
            for host in rules.failed_at_start:
                self._set_service(host, False)
        else:
            self.world.cabling.events.subscribe(FootstepEmitted, self._step)
            self.monitor.detection.add_noise(rules.start_heat)
        self.note("Dispatch online" if self.blue else "Field kit online")

    def note(self, message: str) -> str:
        self.log.append(f"{self.elapsed // 60000:02d}:{self.elapsed // 1000 % 60:02d}  {message}")
        self.log = self.log[-16:]
        return message

    def _step(self, event: FootstepEmitted) -> None:
        if event.source_id != "player" or self.monitor.outcome != "Running":
            return
        if event.position in self.rules.tiles.get(event.room_id, ()):
            penalty = self.tile_cost
            self.monitor.detection.add_noise(penalty)
            self.note(f"Signal tile / +{penalty}% suspicion")
        if event.mode == MovementMode.RUN:
            self.steps += 1
            if self.steps % 2 == 0:
                self.monitor.detection.add_noise(3)

    @property
    def tile_cost(self) -> int:
        return 6 + 2 * min(3, self.monitor.detection.level // 25)

    def _set_service(self, host: str, active: bool) -> None:
        self.tickets[host].failed = not active
        shell = self.monitor.state.hosts[host]
        shell.services["tower.service"].active = active
        shell.journal.append(JournalEntry("tower.service", "Service recovered" if active else "Service outage"))

    @property
    def limit_reached(self) -> bool:
        return self.blackout >= 15000 if self.blue else self.monitor.detection.level >= self.rules.heat_limit

    def online(self, host: str) -> bool:
        ticket = self.tickets.get(host)
        if not self.stations[host].interfaces[0].link_up:
            return False
        return not self.blue or (self.monitor.state.hosts[host].services["tower.service"].active
                                 and not (ticket and ticket.failed))

    def advance(self, ms: int) -> None:
        self.visited.add(self.player.room_id)
        if not self.blue:
            self.elapsed += ms
            return
        # Integrate availability across scheduled events even on a slow client.
        end = self.elapsed + ms
        while self.elapsed < end:
            ready = [t.ready_ms for t in self.tickets.values() if t.ready_ms]
            at = min(end, self.spread_at, *ready)
            offline = sum(not self.online(host) for host in self.stations)
            self.downtime += offline * (at - self.elapsed)
            self.blackout = self.blackout + at - self.elapsed if offline == len(self.stations) else 0
            self.elapsed = at
            if self.limit_reached:
                return
            for host, ticket in self.tickets.items():
                if ticket.ready_ms == at:
                    ticket.ready_ms = 0
                    ticket.repaired = True
                    self._set_service(host, True)
                    self.note(f"{host} repaired / ready to release")
            if at == self.spread_at:
                self.spread_at += self.interval
                for host, ticket in self.tickets.items():
                    if not (ticket.failed or ticket.isolated or ticket.repaired or ticket.task.action == "dismiss"):
                        self._set_service(host, False)
                        self.note(f"Outage / {host} service stopped")
                        break

    @property
    def current(self) -> Assignment | None:
        return next((task for task in self.tasks if task.id not in self.done), None)

    @property
    def uptime(self) -> int:
        return round(100 - 100 * self.downtime / max(1, len(self.stations) * self.elapsed))

    def score(self) -> dict[str, int]:
        result = {"Objectives": round(35 * len(self.done) / len(self.tasks))}
        if self.blue:
            result.update({"Uptime": round(self.uptime * .25),
                           "Response": round(20 * self.monitor.remaining_ms / self.duration_ms),
                           "Diagnosis": max(0, 10 - 5 * self.errors),
                           "Continuity": max(0, 10 - 3 * sum(t.failed or t.isolated for t in self.tickets.values())
                                             - self.downtime // 30000)})
        else:
            result.update({"Stealth": round((100 - self.monitor.detection.level) * .25),
                           "Extraction": 20 if self.tasks[-1].id in self.done else 0,
                           "Resources": max(0, 10 - 3 * self.spent), "Stamp": 10 if self.bonus else 0})
        return result

    def commands(self) -> list[str]:
        if not self.blue:
            return ["op " + verb for verb in ("status", "map", "intel", "access", "inventory", "relay", "collect",
                    "heat", "objectives", "extract", "stamp", "kit courier", "kit scout", "boost", "help")]
        return ["soc " + verb for verb in ("alerts", "incidents", "health", "timeline", "help")] + [
            f"soc {verb} {host}" for verb in ("inspect", "isolate", "patch", "restore", "release", "resolve", "dismiss")
            for host in self.tickets
        ]

    def execute(self, device: str, words: list[str]) -> str:
        if self.monitor.outcome != "Running":
            return "Operation closed."
        if words[0] != self.prefix:
            return f"Wrong team / use {self.prefix} help"
        if len(words) == 1 or words[1] == "help":
            return "\n".join(self.commands())
        if " ".join(words) not in self.commands():
            return f"Unknown action or target / try {self.prefix} help"
        if self.blue:
            return self._soc(device, words[1], words[-1])
        return self._field(device, words[1], words[-1])

    def _soc(self, device: str, verb: str, host: str) -> str:
        if verb == "health":
            return "\n".join(f"{h} / {'ONLINE' if self.online(h) else 'OFFLINE'}" for h in self.stations)
        if verb == "timeline":
            return "\n".join(self.log)
        if verb in ("alerts", "incidents"):
            return "\n".join(f"{h} / {self.ticket_status(t)}" for h, t in self.tickets.items()
                             if verb == "incidents" or t.task.id not in self.done) or "No open alerts"
        ticket = self.tickets[host]
        task = ticket.task
        if task.id in self.done:
            return "Ticket already closed"
        if verb == "inspect":
            ticket.inspected = True
            return self.note(f"{host} / {task.evidence}")
        if not ticket.inspected:
            return f"Inspect the report first / soc inspect {host}"
        if ticket.ready_ms:
            return self.ticket_status(ticket)
        if verb == "dismiss":
            if task.action == "dismiss" and not ticket.isolated:
                self.done.add(task.id)
                return self.note(f"{host} / scheduled work confirmed")
            if task.action != "dismiss":
                self.errors += 1
            return "Cannot dismiss an active fault or isolated device"
        if verb in ("isolate", "release"):
            isolate = verb == "isolate"
            if isolate == ticket.isolated:
                return self.ticket_status(ticket)
            if not isolate and not ticket.repaired and task.action != "dismiss":
                return "Repair locally before returning the line to service"
            if isolate and task.action == "dismiss":
                self.errors += 1
            ticket.isolated = isolate
            self.world.cabling.set_interface_admin_up(PortRef(host, self.stations[host].interfaces[0].id), not isolate)
            return self.note(f"{host} / {'isolated' if isolate else 'released'}")
        if verb in ("patch", "restore"):
            if device != host:
                return f"Local repair required / open {host}"
            if not ticket.isolated or ticket.repaired:
                return "Repair requires an isolated, unrepaired station"
            if task.action != verb:
                self.errors += 1
                return "Diagnosis mismatch / review the evidence"
            ticket.ready_ms = self.elapsed + (4000 if verb == "patch" else 6000)
            return self.note(f"{host} / {verb} started")
        if ticket.repaired and not ticket.isolated and self.online(host):
            self.done.add(task.id)
            return self.note(f"{host} / service verified, ticket closed")
        return "Verify repair, release and physical link before closing"

    def ticket_status(self, ticket: Ticket) -> str:
        if ticket.task.id in self.done:
            return "Closed"
        if ticket.ready_ms:
            return f"Repair in progress / {ceil((ticket.ready_ms - self.elapsed) / 1000)}s"
        if ticket.repaired:
            return "Ready to release" if ticket.isolated else "Verify link and resolve"
        if ticket.isolated:
            return "Isolated"
        if ticket.failed:
            return "Outage"
        return "Inspected" if ticket.inspected else "New report"

    @property
    def kit_open(self) -> bool:
        return not (self.done or self.spent or self.bonus)

    def _field(self, device: str, verb: str, arg: str) -> str:
        task = self.current
        heat = self.monitor.detection.level
        if verb == "map":
            return "\n".join(f"{h} / {d.room_id}" for h, d in self.stations.items() if d.room_id in self.visited)
        if verb == "objectives":
            return "\n".join(("[x] " if t.id in self.done else "[ ] ") + t.id for t in self.tasks)
        if verb == "inventory":
            return f"{self.kit} / {self.charges} charges / stamp {'collected' if self.bonus else 'available'}"
        if verb == "heat":
            return f"Suspicion {heat}% / limit {self.rules.heat_limit}% / running raises suspicion"
        if verb == "kit":
            if not self.kit_open:
                return "Kit locked after first use"
            self.kit = arg
            self.charges = 3 if arg == "courier" else 2
            return self.note(f"Kit / {arg} / {self.charges} charges")
        if verb == "boost":
            if not self.charges or not heat:
                return "Requires suspicion and one charge"
            self.charges -= 1
            self.spent += 1
            self.monitor.detection.cool_down(15 if self.kit == "scout" else 8)
            return self.note("Field charge spent")
        if verb == "stamp":
            if heat >= 75:
                return "Critical alert / optional stamp suspended"
            if self.bonus or device != self.rules.bonus_target or not self.charges:
                return f"Optional stamp / {self.rules.bonus_target} / requires one charge, once only"
            self.charges -= 1
            self.spent += 1
            self.bonus = True
            return self.note("Optional stamp collected")
        if not task:
            return "Route complete"
        if verb in ("intel", "status"):
            return (f"{task.id} / {self.stations[task.host].room_id} / op {task.action}\n"
                    f"Optional stamp at {self.rules.bonus_target} / op stamp\n"
                    "Kit before first task / courier 3 charges or scout 2 stronger boosts")
        if verb != task.action or device != task.host:
            return f"Next checkpoint / {task.id}"
        if not self.online(device):
            return "Station offline / restore its physical link"
        self.done.add(task.id)
        self.monitor.detection.add_noise({"access": 4, "relay": 9, "collect": 7, "extract": 0}[verb])
        return self.note(f"{task.id} / confirmed")

    def guidance(self, task: Assignment) -> tuple[str, str]:
        """Only offer the next valid interaction. The diagnosis stays with the player."""
        host = task.host
        if not self.blue:
            return f"op {task.action}", f"Open {host} / op {task.action}. Use op intel for optional tasks."
        ticket = self.tickets[host]
        if not ticket.inspected:
            return f"soc inspect {host}", "Read the report. Dismiss scheduled work or isolate a fault."
        if ticket.ready_ms:
            return "", self.ticket_status(ticket)
        if ticket.repaired:
            if ticket.isolated:
                return f"soc release {host}", "Return the repaired line to service."
            if not self.online(host):
                return "", "Check the physical cable and switch port."
            return f"soc resolve {host}", "Verify service and close this incident."
        if ticket.isolated:
            return "", f"Local repair / soc patch {host} or soc restore {host}. Release if authorized."
        return "", f"Check the log / soc dismiss {host} or soc isolate {host}."

    def report(self) -> dict[str, object]:
        task = self.current
        command, hint = self.guidance(task) if task else ("", "")
        result = {
            "track": self.track, "hint": hint, "command": command, "log": list(self.log),
            "target": task.host if task else "", "visited": sorted(self.visited),
        }
        if self.monitor.outcome != "Running":
            result["score"] = self.score()
        if self.monitor.outcome == "Won":
            if self.blue and not self.errors and self.uptime >= 90:
                result["medal"] = "Steady hand"
            elif not self.blue and self.bonus and self.monitor.detection.level < 50:
                result["medal"] = "Ghost courier"
        if self.blue:
            offline = [h for h in self.stations if not self.online(h)]
            result.update({
                "uptime": self.uptime, "offline": offline, "total": len(self.stations),
                "isolated": sum(t.isolated for t in self.tickets.values()),
                "open": len(self.tasks) - len(self.done),
                "spread": ceil((self.spread_at - self.elapsed) / 1000) if any(
                    not (t.isolated or t.repaired or t.failed or t.task.action == "dismiss")
                    for t in self.tickets.values()) else 0,
                "outage": ceil((15000 - self.blackout) / 1000) if self.blackout else 0,
                "reports": [{"source_id": h, "severity": "ok" if t.task.id in self.done else "warn",
                             "message": f"{h} / {self.ticket_status(t)}"} for h, t in self.tickets.items()],
            })
        else:
            heat = self.monitor.detection.level
            result.update({
                "heat_limit": self.rules.heat_limit, "kit_open": self.kit_open, "kit": self.kit, "charges": self.charges,
                "tiles": self.rules.tiles.get(self.player.room_id, ()), "tile_cost": self.tile_cost,
                "stamp": self.bonus, "bonus_target": self.rules.bonus_target,
                "level": ("Normal", "Watch", "Alert", "Critical", "Lockdown")[heat // 25],
                "seals": sum(t.id in self.done and t.action == "collect" for t in self.tasks),
                "passes": sum(t.id in self.done and t.action == "access" for t in self.tasks),
            })
        return result
