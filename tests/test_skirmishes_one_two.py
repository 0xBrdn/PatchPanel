from pathlib import Path

import pytest

pygame = pytest.importorskip("pygame")

from patchpanel.cli.ios.session import IosSession
from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.core.events import PortRef
from patchpanel.core.mission_monitor import Outcome
from patchpanel.core.mission_score import score_mission
from patchpanel.ui.inventory import InventoryModal
from patchpanel.ui.menu import scenarios

pytestmark = pytest.mark.v1


def skirmish(number):
    root = Path(__file__).resolve().parents[1] / "scenarios"
    return next(s for s in scenarios(root) if s.path and s.path.parent.name == "skirmish"
                and s.path.name.startswith(number))


def configure_port(layout, command):
    ios = IosSession("SW-B", switch=layout.ios_devices["SW-B"], cabling=layout.world.cabling)
    for line in ("enable", "configure terminal", "interface Gi0/2", command):
        ios.execute(line)


def test_trace_disconnect_and_secure_rogue_jack():
    scenario = skirmish("01-")
    layout, mission = scenario.start("Blue")
    world = layout.world
    path = world.cabling.trace_path(PortRef("appliance", "eth0"))
    assert path[1:] == (PortRef("B-12"), PortRef("PP-B", "B12"), PortRef("SW-B", "Gi0/2"))
    inventory = InventoryModal(world, world.actors[0], "meeting-b", "B-12")
    for _ in range(len(inventory.items)):
        if inventory.items[inventory.item].id == "guest-lead":
            break
        inventory.handle(pygame.K_DOWN)
    inventory.handle(pygame.K_RETURN)
    assert mission.advance(1000) == Outcome.RUNNING
    assert mission.results["Isolate the appliance"]
    configure_port(layout, "switchport port-security")
    assert mission.advance(1000) == Outcome.WON
    assert score_mission(mission).percent == 100
    assert not scenario.start("Blue")[1].results["Isolate the appliance"]


def test_correlate_alerts_and_restore_trusted_dhcp():
    scenario = skirmish("02-")
    layout, mission = scenario.start("Blue")
    evidence = LinuxShell(layout.linux_hosts["room-pc"]).execute("journalctl -u network-monitor")
    assert evidence.exit_code == 0
    assert "DHCP alert" in evidence.stdout and "ARP alert" in evidence.stdout
    assert evidence.stdout.count("02:00:00:00:09:12") == 2
    configure_port(layout, "shutdown")
    assert mission.advance(1000) == Outcome.RUNNING
    assert mission.results["Isolate the source port"]
    assert LinuxShell(layout.linux_hosts["branch-srv"]).execute("systemctl start dhcp").exit_code == 0
    assert mission.advance(1000) == Outcome.WON
    _, replay = scenario.start("Blue")
    assert not replay.results["Restore approved DHCP"]
    assert replay.advance(900000) == Outcome.TIMED_OUT
