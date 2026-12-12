from pathlib import Path

import pytest

from patchpanel.bridge.gameplay import Gameplay
from patchpanel.bridge.schema import GameAction
from patchpanel.cli.ios.session import IosSession
from patchpanel.core.mission_monitor import Outcome

pytestmark = pytest.mark.v1


def test_chapter_four_correlates_evidence_and_contains_incident():
    chapter = next((Path(__file__).resolve().parents[1] / "scenarios/campaign").glob("04-*.yaml"))
    with pytest.raises(ValueError, match="Blue Team"):
        Gameplay(chapter, "Red")
    game = Gameplay(chapter, "Blue")
    layout, mission = game.services, game.monitor
    capture, = next(iter(layout.linux_hosts["archive-srv"].captures.values())).snapshot()
    assert capture.interface.owner_id == "archive-srv"
    assert str(capture.frame.payload.sender_ip) == "192.0.2.48"
    switch = layout.ios_devices["ASW"]
    ios = IosSession("ASW", switch=switch, cabling=layout.world.cabling)
    table = ios.execute("show mac address-table")
    assert capture.frame.source_mac.replace(":", "") in table.replace(".", "") and "Gi0/2" in table

    domain = layout.domains[0]
    evidence = " ".join(f"{int(e.event_id)} {e}" for e in domain.security_events)
    assert all(value in evidence for value in ("4728", "temp-records", "Archive Administrators"))
    for command in ("enable", "configure terminal", "interface Gi0/2", "shutdown"):
        ios.execute(command)
    assert mission.advance(1000) == Outcome.RUNNING
    assert mission.results["Isolate the unauthorized endpoint"]
    assert mission.results["Keep the archive online"]

    game.game_action(GameAction("lock_account", "temp-records", domain.name))
    assert mission.advance(1000) == Outcome.WON
    replay = Gameplay(chapter, "Blue").monitor
    assert not replay.results["Lock the compromised account"]
    assert not replay.results["Isolate the unauthorized endpoint"]
    assert replay.advance(300000) == Outcome.TIMED_OUT
