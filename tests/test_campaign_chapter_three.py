from pathlib import Path

import pytest

pytest.importorskip("pygame")

from patchpanel.cli.ios.session import IosSession
from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.core.mission_monitor import Outcome
from patchpanel.network.switch import Dot1xState
from patchpanel.ui.menu import scenarios

pytestmark = pytest.mark.v1


def test_chapter_three_authenticates_staff_and_rejects_the_visitor():
    chapter = next(s for s in scenarios(Path(__file__).resolve().parents[1] / "scenarios")
                   if s.path and s.path.name.startswith("03-"))
    layout, mission = chapter.start("Blue")
    assert not any(mission.results.values())
    switch = layout.ios_devices["NAC1"]
    ios = IosSession("NAC1", switch=switch, cabling=layout.world.cabling)
    for command in ("enable", "configure terminal", "dot1x system-auth-control", "interface Gi0/1",
                    "authentication port-control auto", "exit", "interface Gi0/2",
                    "authentication port-control auto", "mab", "end"):
        ios.execute(command)
    staff = LinuxShell(layout.linux_hosts["staff-pc"])
    assert staff.execute("wpa_cli reassociate").exit_code == 1
    assert switch.dot1x_state("Gi0/1") == Dot1xState.UNAUTHORIZED
    for command in ("configure terminal", "vlan 20", "name Staff", "end"):
        ios.execute(command)
    assert staff.execute("wpa_cli reassociate").exit_code == 0
    assert switch.access_vlan("Gi0/1") == 20
    assert mission.advance(1000) == Outcome.RUNNING

    visitor = LinuxShell(layout.linux_hosts["visitor"])
    assert visitor.execute("wpa_cli reassociate").exit_code == 1
    assert switch.dot1x_state("Gi0/2") == Dot1xState.UNAUTHORIZED
    event = layout.domains[0].security_events[-1]
    assert (event.account, event.method, event.event_id) == ("Visitor", "RADIUS", 4625)
    assert mission.advance(1000) == Outcome.WON
    assert not any(chapter.start("Blue")[1].results.values())
