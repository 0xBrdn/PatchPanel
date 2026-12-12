from pathlib import Path

import pytest

from patchpanel.bridge.gameplay import Gameplay
from patchpanel.cli.ios.session import IosSession
from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.core.events import PortRef
from patchpanel.core.mission_monitor import Outcome
from patchpanel.core.mission_score import score_mission

pytestmark = pytest.mark.v1


def skirmish(number):
    root = Path(__file__).resolve().parents[1] / "scenarios"
    return next((root / "skirmish").glob(number + "*.yaml"))


def configure_port(layout, command):
    ios = IosSession("SW-B", switch=layout.ios_devices["SW-B"], cabling=layout.world.cabling)
    for line in ("enable", "configure terminal", "interface Gi0/2", command):
        ios.execute(line)


def test_trace_disconnect_and_secure_rogue_jack():
    scenario = skirmish("01-")
    game = Gameplay(scenario, "Blue")
    layout, mission = game.services, game.monitor
    world = layout.world
    path = world.cabling.trace_path(PortRef("appliance", "eth0"))
    assert path[1:] == (PortRef("B-12"), PortRef("PP-B", "B12"), PortRef("SW-B", "Gi0/2"))
    jack = PortRef("B-12")
    lead = world.cabling.cable_at(jack)
    assert lead.id == "guest-lead"
    world.cabling.unplug(lead, jack)
    assert mission.advance(1000) == Outcome.RUNNING
    assert mission.results["Isolate the appliance"]
    configure_port(layout, "switchport port-security")
    assert mission.advance(1000) == Outcome.WON
    assert score_mission(mission).percent == 100
    assert not Gameplay(scenario, "Blue").monitor.results["Isolate the appliance"]


def test_correlate_alerts_and_restore_trusted_dhcp():
    scenario = skirmish("02-")
    game = Gameplay(scenario, "Blue")
    layout, mission = game.services, game.monitor
    evidence = LinuxShell(layout.linux_hosts["room-pc"]).execute("journalctl -u network-monitor")
    assert evidence.exit_code == 0
    assert "DHCP alert" in evidence.stdout and "ARP alert" in evidence.stdout
    assert evidence.stdout.count("02:00:00:00:09:12") == 2
    configure_port(layout, "shutdown")
    assert mission.advance(1000) == Outcome.RUNNING
    assert mission.results["Isolate the source port"]
    assert LinuxShell(layout.linux_hosts["branch-srv"]).execute("systemctl start dhcp").exit_code == 0
    assert mission.advance(1000) == Outcome.WON
    replay = Gameplay(scenario, "Blue").monitor
    assert not replay.results["Restore approved DHCP"]
    assert replay.advance(900000) == Outcome.TIMED_OUT
