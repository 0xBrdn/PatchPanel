from pathlib import Path
from typing import Literal

import pytest

from patchpanel.bridge.gameplay import Gameplay
from patchpanel.core.mission_monitor import Outcome

pytestmark = pytest.mark.v1

SCENARIOS = Path(__file__).resolve().parents[1] / "scenarios"
CAMPAIGN = (
    "campaign/01-small-office-lan-and-cabling.yaml",
    "campaign/02-vlans-trunks-and-perimeter-acls.yaml",
    "campaign/03-802.1x-radius-and-mini-ad.yaml",
)
BLUE_ONLY = (
    "campaign/04-live-breach-and-incident-response.yaml",
    "skirmish/01-rogue-jack-in-meeting-room-b.yaml",
    "skirmish/02-dhcp-spoof-and-arp-poisoning.yaml",
    "skirmish/03-broken-802.1x-supplicant.yaml",
    "skirmish/04-ad-privilege-escalation.yaml",
)


@pytest.mark.parametrize(("filename", "role"), [
    *((path, role) for path in CAMPAIGN for role in ("Blue", "Red")),
    *((path, "Blue") for path in BLUE_ONLY),
])
def test_scenario_clock(filename: str, role: Literal["Blue", "Red"]) -> None:
    game = Gameplay(SCENARIOS / filename, role)
    mission = game.monitor
    assert mission is not None
    initial_time = mission.remaining_ms
    game.advance(.05)
    assert game.world.clock.tick > 0
    assert mission.remaining_ms < initial_time
    assert mission.outcome == Outcome.RUNNING
