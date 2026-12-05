from pathlib import Path
from typing import Literal

import pytest

pygame = pytest.importorskip("pygame")

from patchpanel.core.mission_monitor import Outcome
from patchpanel.ui.__main__ import run
from patchpanel.ui.menu import scenarios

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
def test_v1_scenario_runs_in_game_loop(
    filename: str, role: Literal["Blue", "Red"], monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    choice = next(choice for choice in scenarios(SCENARIOS) if choice.path == SCENARIOS / filename)
    layout, mission = choice.start(role)
    assert mission is not None
    initial_time = mission.remaining_ms

    def stop_after_tick(dt: float) -> None:
        pygame.event.post(pygame.event.Event(pygame.QUIT))

    run(stop_after_tick, room_map=layout, monitor=mission)
    assert layout.world.clock.tick > 0
    assert mission.remaining_ms < initial_time
    assert mission.outcome == Outcome.RUNNING
