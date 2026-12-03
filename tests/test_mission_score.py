import pytest

from patchpanel.ad.domain import Domain
from patchpanel.ad.events import EventId
from patchpanel.core.mission import DirectoryEvent, MissionState
from patchpanel.core.mission_monitor import MissionMonitor, Outcome
from patchpanel.core.mission_score import score_mission
from patchpanel.core.topology import World

pytestmark = pytest.mark.v1


@pytest.mark.parametrize(("role", "met", "posture"), [
    ("Blue", 0, "Weak"), ("Blue", 1, "Mixed"), ("Blue", 3, "Strong"),
    ("Red", 0, "Strong"), ("Red", 1, "Mixed"), ("Red", 3, "Weak"),
])
def test_score_from_final_objectives(role, met, posture):
    domain = Domain("lab")
    goals = [DirectoryEvent(name, "lab", EventId.LOGON, name) for name in ("ann", "ben", "cam")]
    monitor = MissionMonitor(goals, MissionState(World([]), domains={"lab": domain}), duration_ms=10, role=role)
    with pytest.raises(ValueError):
        score_mission(monitor)
    for goal in goals[:met]:
        domain.record_logon(goal.id, "Kerberos")
    monitor.advance(1 if met == 3 else 10)
    score = score_mission(monitor)
    assert score.outcome == (Outcome.WON if met == 3 else Outcome.TIMED_OUT)
    assert score.completed == met
    assert score.percent == round(100 * met / 3)
    assert score.posture == posture
    assert score.objectives == tuple((goal.id, i < met) for i, goal in enumerate(goals))
