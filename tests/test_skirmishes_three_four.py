from pathlib import Path

import pytest

from patchpanel.bridge.gameplay import Gameplay
from patchpanel.bridge.schema import GameAction
from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.core.mission_monitor import Outcome

pytestmark = pytest.mark.v1


def skirmish(number):
    root = Path(__file__).resolve().parents[1] / "scenarios"
    return next((root / "skirmish").glob(number + "*.yaml"))


def test_repair_supplicant_identity():
    scenario = skirmish("03-")
    game = Gameplay(scenario, "Blue")
    layout, mission = game.services, game.monitor
    shell = LinuxShell(layout.linux_hosts["staff-pc"])
    assert "old-desk" in shell.execute("journalctl -u wpa_supplicant").stdout
    assert shell.execute("wpa_cli reassociate").exit_code == 1
    assert mission.advance(1000) == Outcome.RUNNING
    assert shell.execute("wpa_cli set_network 0 identity Riley").exit_code == 0
    assert shell.execute("wpa_cli reassociate").exit_code == 0
    assert layout.ios_devices["NAC1"].access_vlan("Gi0/1") == 20
    assert mission.advance(1000) == Outcome.WON
    assert not any(Gameplay(scenario, "Blue").monitor.results.values())


def test_triage_privileged_group_change():
    scenario = skirmish("04-")
    game = Gameplay(scenario, "Blue")
    layout, mission = game.services, game.monitor
    assert mission.advance(1) == Outcome.RUNNING
    domain = layout.domains[0]
    evidence = " ".join(f"{int(e.event_id)} {e}" for e in domain.security_events)
    assert all(value in evidence for value in ("4728", "shift-temp", "Records Administrators"))
    game.game_action(GameAction("lock_account", "shift-temp", domain.name))
    assert mission.advance(1000) == Outcome.WON
    replay = Gameplay(scenario, "Blue").monitor
    assert not replay.results["Contain the elevated account"]
    assert replay.advance(600000) == Outcome.TIMED_OUT
