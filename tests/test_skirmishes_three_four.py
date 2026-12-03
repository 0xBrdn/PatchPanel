from pathlib import Path

import pytest

pygame = pytest.importorskip("pygame")

from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.core.mission_monitor import Outcome
from patchpanel.ui.menu import scenarios
from patchpanel.ui.security_panel import SecurityPanel

pytestmark = pytest.mark.v1


def skirmish(number):
    root = Path(__file__).resolve().parents[1] / "scenarios"
    return next(s for s in scenarios(root) if s.path and s.path.parent.name == "skirmish"
                and s.path.name.startswith(number))


def test_repair_supplicant_identity():
    scenario = skirmish("03-")
    layout, mission = scenario.start("Blue")
    shell = LinuxShell(layout.linux_hosts["staff-pc"])
    assert "old-desk" in shell.execute("journalctl -u wpa_supplicant").stdout
    assert shell.execute("wpa_cli reassociate").exit_code == 1
    assert mission.advance(1000) == Outcome.RUNNING
    assert shell.execute("wpa_cli set_network 0 identity Riley").exit_code == 0
    assert shell.execute("wpa_cli reassociate").exit_code == 0
    assert layout.ios_devices["NAC1"].access_vlan("Gi0/1") == 20
    assert mission.advance(1000) == Outcome.WON
    assert not any(scenario.start("Blue")[1].results.values())


def test_triage_privileged_group_change():
    scenario = skirmish("04-")
    layout, mission = scenario.start("Blue")
    assert mission.advance(1) == Outcome.RUNNING
    panel = SecurityPanel(layout)
    panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB))
    evidence = " ".join(panel.rows())
    assert all(value in evidence for value in ("4728", "shift-temp", "Records Administrators"))
    panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT))
    panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN))
    panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_l))
    assert mission.advance(1000) == Outcome.WON
    _, replay = scenario.start("Blue")
    assert not replay.results["Contain the elevated account"]
    assert replay.advance(600000) == Outcome.TIMED_OUT
