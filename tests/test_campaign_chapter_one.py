from pathlib import Path

import pytest

from patchpanel.bridge.gameplay import Gameplay
from patchpanel.cli.ios.session import IosSession
from patchpanel.core.cabling import PortRef
from patchpanel.core.mission_monitor import Outcome
from patchpanel.core.mission_score import score_mission

pytestmark = pytest.mark.v1


def test_small_office_cabling_and_vlan_repair():
    chapter = next((Path(__file__).resolve().parents[1] / "scenarios/campaign").glob("01-small-office*.yaml"))
    game = Gameplay(chapter, "Blue")
    layout, mission = game.services, game.monitor
    assert mission.outcome == Outcome.RUNNING
    assert not any(mission.results.values())

    desk = PortRef("desk-pc", "eth0")
    lead = next(item for item in layout.world.actors[0].inventory if item.id == "desk-lead")
    layout.world.cabling.plug(lead, PortRef("J1"))
    layout.world.cabling.plug(lead, desk)
    assert layout.world.cabling.trace_path(desk) == (desk, PortRef("J1"), PortRef("PP1", "A1"), PortRef("SW1", "Gi0/1"))
    assert mission.advance(1000) == Outcome.RUNNING
    assert sum(mission.results.values()) == 2

    session = IosSession("SW1", switch=layout.ios_devices["SW1"], cabling=layout.world.cabling)
    for command in ("enable", "configure terminal", "vlan 20", "name Staff", "exit",
                    "interface Gi0/1", "switchport access vlan 20", "end"):
        session.execute(command)
    assert mission.advance(1000) == Outcome.WON
    assert score_mission(mission).percent == 100
    assert not any(Gameplay(chapter, "Blue").monitor.results.values())
