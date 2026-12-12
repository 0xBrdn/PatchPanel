from pathlib import Path

import pytest

from patchpanel.bridge.gameplay import Gameplay
from patchpanel.bridge.schema import GameAction
from patchpanel.cli.ios.session import IosSession
from patchpanel.core.mission_monitor import Outcome


@pytest.mark.parametrize(("response_tick", "expected"), [(10800, Outcome.WON), (10801, Outcome.TIMED_OUT)])
def test_records_center_containment_deadline(response_tick: int, expected: Outcome) -> None:
    chapter = next((Path(__file__).resolve().parents[1] / "scenarios/campaign").glob("06-ransomware*.yaml"))
    with pytest.raises(ValueError, match="Blue"):
        Gameplay(chapter, "Red")
    game = Gameplay(chapter, "Blue")
    layout, mission = game.services, game.monitor
    assert mission is not None and not any(mission.results.values())
    for _ in range(response_tick):
        layout.world.clock.advance()
    game.presentation_entities()
    alerts = game._rules.evaluate(game._records)
    assert [a.trigger.host for a in alerts if a.rule_id in ("share-impact", "second-server")] == [
        "files-east", "files-east", "files-west",
    ]
    for rule in ("share-impact", "second-server", "backup-account-elevated"):
        record = next(alert.trigger for alert in alerts if alert.rule_id == rule)
        if record.source == "ad":
            game.game_action(GameAction("lock_account", record.fields["account"], record.host))
        else:
            game.game_action(GameAction("isolate_host", record.host))
    assert mission.advance(round(layout.world.clock.sim_time * 1000)) == Outcome.RUNNING
    ios = IosSession("ASW", switch=layout.ios_devices["ASW"], cabling=layout.world.cabling)
    for command in ("enable", "configure terminal",
                    "access-list 110 deny tcp host 192.0.2.30 host 192.0.2.10 eq 445",
                    "interface Gi0/3", "ip access-group 110 in", "shutdown"):
        ios.execute(command)
    if expected == Outcome.TIMED_OUT:
        assert mission.advance(1) == Outcome.RUNNING
    assert mission.advance(300000 if expected == Outcome.TIMED_OUT else 1) == expected
