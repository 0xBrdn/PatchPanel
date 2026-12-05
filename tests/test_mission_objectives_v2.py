from pathlib import Path

from patchpanel.ad.auth import AuthenticationService
from patchpanel.ad.domain import Domain
from patchpanel.cli.linux.state import ShellState
from patchpanel.core.actor import Actor, Badge
from patchpanel.core.clock import SimClock
from patchpanel.core.events import CameraDetected
from patchpanel.core.mission import MissionState, load_objectives
from patchpanel.core.mission_monitor import MissionMonitor, Outcome
from patchpanel.core.topology import World
from patchpanel.core.world import Room
from patchpanel.siem.triage import IncidentResolved


def test_v2_objectives_follow_mission_evidence(tmp_path: Path) -> None:
    path = tmp_path / "mission.yaml"
    path.write_text("""objectives:
  - {id: quiet, type: stealth_cap, max_detection: 10}
  - {id: unseen, type: no_camera_sightings}
  - {id: closed, type: incident_closed, entity: desk}
  - {id: badge, type: credential_obtained, credential: staff}
  - {id: admin, type: domain_admin_reached, domain: lab, host: desk}
  - {id: fast, type: containment_time, host: desk, max_ms: 100}
""", encoding="utf-8")
    actor = Actor("player", "office", (1, 1))
    world = World([Room("office", "Office")], actors=[actor], clock=SimClock(0.1))
    bus = world.cabling.events
    host = ShellState("lee", "desk", events=bus)
    domain = Domain("lab")
    domain.add_user("lee", "fixture")
    domain.add_group("Domain Admins", privileged=True)
    domain.add_member("Domain Admins", "lee")
    host.directory = AuthenticationService(domain)
    monitor = MissionMonitor(load_objectives(path), MissionState(world, hosts={"desk": host}),
                             role="Blue", duration_ms=1000)
    assert monitor.results == dict(quiet=True, unseen=True, closed=False, badge=False, admin=False, fast=False)
    world.clock.advance()
    host.edr.isolate_host()
    bus.publish(IncidentResolved("desk", 0))
    bus.publish(CameraDetected("cam", "player", "office", (1, 1), 1))
    actor.inventory.append(Badge("staff", 1))
    host.directory_ticket = host.directory.authenticate("lee", "fixture")
    monitor.detection.add_noise(11)
    assert monitor.advance(100) == Outcome.RUNNING
    assert monitor.results == dict(quiet=False, unseen=False, closed=True, badge=True, admin=True, fast=True)
    actor.inventory.clear()
    host.directory_ticket = None
    monitor.advance(100)
    assert monitor.results["badge"] and monitor.results["admin"]


def test_sighting_constraint_alone_requires_surviving_the_interval(tmp_path: Path) -> None:
    path = tmp_path / "mission.yaml"
    path.write_text("objectives: [{type: no_camera_sightings, id: unseen}]", encoding="utf-8")
    monitor = MissionMonitor(load_objectives(path), MissionState(World([])), role="Red", duration_ms=10)
    assert monitor.advance(9) == Outcome.RUNNING
    assert monitor.advance(1) == Outcome.WON
