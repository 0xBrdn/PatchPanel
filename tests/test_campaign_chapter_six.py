from pathlib import Path

import pygame
import pytest

from patchpanel.cli.ios.session import IosSession
from patchpanel.core.mission_monitor import Outcome
from patchpanel.ui.menu import scenarios
from patchpanel.ui.siem_console import SiemConsole


@pytest.mark.parametrize(("response_tick", "expected"), [(10800, Outcome.WON), (10801, Outcome.TIMED_OUT)])
def test_records_center_containment_deadline(response_tick: int, expected: Outcome) -> None:
    root = Path(__file__).resolve().parents[1] / "scenarios"
    chapter = next(s for s in scenarios(root) if s.path and s.path.name.startswith("06-ransomware"))
    with pytest.raises(ValueError, match="Blue"):
        chapter.start("Red")
    layout, mission = chapter.start("Blue")
    assert mission is not None and not any(mission.results.values())
    console = SiemConsole(layout, mission.triage)
    try:
        for _ in range(response_tick):
            layout.world.clock.advance()
        console.update()
        assert [a.trigger.host for a in console.alerts if a.rule_id in ("share-impact", "second-server")] == [
            "files-east", "files-east", "files-west",
        ]
        for rule in ("share-impact", "second-server", "backup-account-elevated"):
            console.index = next(i for i, alert in enumerate(console.alerts) if alert.rule_id == rule)
            console.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r))
        assert mission.advance(round(layout.world.clock.sim_time * 1000)) == Outcome.RUNNING
        ios = IosSession("ASW", switch=layout.ios_devices["ASW"], cabling=layout.world.cabling)
        for command in ("enable", "configure terminal",
                        "access-list 110 deny tcp host 192.0.2.30 host 192.0.2.10 eq 445",
                        "interface Gi0/3", "ip access-group 110 in", "shutdown"):
            ios.execute(command)
        if expected == Outcome.TIMED_OUT:
            assert mission.advance(1) == Outcome.RUNNING
        assert mission.advance(300000 if expected == Outcome.TIMED_OUT else 1) == expected
    finally:
        console.close()
