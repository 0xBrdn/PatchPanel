from pathlib import Path

import pytest

pygame = pytest.importorskip("pygame")

from patchpanel.cli.ios.session import IosSession
from patchpanel.core.mission_monitor import Outcome
from patchpanel.ui.menu import scenarios
from patchpanel.ui.packet_inspector import PacketInspector
from patchpanel.ui.security_panel import SecurityPanel

pytestmark = pytest.mark.v1


def test_chapter_four_correlates_evidence_and_contains_incident():
    chapter = next(s for s in scenarios(Path(__file__).resolve().parents[1] / "scenarios")
                   if s.path and s.path.name.startswith("04-"))
    with pytest.raises(ValueError, match="Blue Team"):
        chapter.start("Red")
    layout, mission = chapter.start("Blue")
    inspector = PacketInspector(layout)
    capture, = inspector.rows()
    assert capture.interface.owner_id == "archive-srv"
    assert str(capture.frame.payload.sender_ip) == "192.0.2.48"
    switch = layout.ios_devices["ASW"]
    ios = IosSession("ASW", switch=switch, cabling=layout.world.cabling)
    table = ios.execute("show mac address-table")
    assert capture.frame.source_mac.replace(":", "") in table.replace(".", "") and "Gi0/2" in table

    panel = SecurityPanel(layout)
    panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB))
    evidence = " ".join(panel.rows())
    assert all(value in evidence for value in ("4728", "temp-records", "Archive Administrators"))
    for command in ("enable", "configure terminal", "interface Gi0/2", "shutdown"):
        ios.execute(command)
    assert mission.advance(1000) == Outcome.RUNNING
    assert mission.results["Isolate the unauthorized endpoint"]
    assert mission.results["Keep the archive online"]

    panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT))
    panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN))
    panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_l))
    assert mission.advance(1000) == Outcome.WON
    _, replay = chapter.start("Blue")
    assert not replay.results["Lock the compromised account"]
    assert not replay.results["Isolate the unauthorized endpoint"]
    assert replay.advance(300000) == Outcome.TIMED_OUT
