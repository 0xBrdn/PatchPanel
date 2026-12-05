from pathlib import Path

import pytest

from patchpanel.core.cabling import EthernetCable, PortRef
from patchpanel.core.mission_monitor import Outcome
from patchpanel.core.mission_score import score_mission
from patchpanel.ui.menu import scenarios


@pytest.mark.parametrize(("noise", "outcome"), [(10, Outcome.WON), (11, Outcome.RUNNING)])
def test_review_link_replays_directory_session_under_stealth_cap(noise: int, outcome: Outcome) -> None:
    root = Path(__file__).resolve().parents[1] / "scenarios"
    chapter = next(s for s in scenarios(root) if s.path and s.path.name.startswith("07-red-team"))
    with pytest.raises(ValueError, match="Red"):
        chapter.start("Blue")
    layout, mission = chapter.start("Red")
    assert mission is not None
    world = layout.world
    player = world.actors[0]
    host = layout.linux_hosts["review-terminal"]
    assert player.move_through(world.doors[0], (17, 8), world.cabling.events)
    cable = next(item for item in player.inventory if isinstance(item, EthernetCable))
    world.cabling.plug(cable, PortRef("review-terminal", "eth0"))
    assert not host.has_directory_session and mission.advance(100) == Outcome.RUNNING
    mission.detection.add_noise(noise)
    world.cabling.plug(cable, PortRef("replay-station", "eth0"))
    assert host.has_directory_session
    assert len([e for e in host.journal if e.unit == "directory-replay.service"]) == 6
    assert mission.advance(100) == outcome
    if outcome == Outcome.WON:
        assert score_mission(mission).stealth_percent == 90
