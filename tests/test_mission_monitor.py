import pytest

from patchpanel.ad.domain import Domain
from patchpanel.ad.events import EventId
from patchpanel.core.mission import DirectoryEvent, MissionState
from patchpanel.core.mission_monitor import MissionMonitor, Outcome
from patchpanel.core.topology import World

pytestmark = pytest.mark.v1


def mission(role, limit=2):
    domain = Domain("lab")
    domain.record_logon("old", "Kerberos", failure="Denied")
    goal = DirectoryEvent("login", "lab", EventId.LOGON, "operator")
    state = MissionState(World([]), domains={"lab": domain})
    return domain, MissionMonitor([goal], state, role=role, duration_ms=1000, detection_limit=limit)


def test_red_detection_only_counts_new_security_events_once():
    domain, monitor = mission("Red")
    domain.record_logon("guest", "Kerberos")
    domain.record_logon("guest", "Kerberos", failure="Denied")
    assert monitor.advance(100) == Outcome.RUNNING
    assert monitor.advance(200) == Outcome.RUNNING
    assert (monitor.noise, monitor.remaining_ms) == (1, 700)
    domain.record_logon("guest", "Kerberos", failure="Denied")
    domain.record_logon("operator", "Kerberos")
    assert monitor.advance(1) == Outcome.DETECTED
    assert monitor.advance(999) == Outcome.DETECTED
    assert monitor.remaining_ms == 699


@pytest.mark.parametrize(("elapsed", "expected"), [(999, Outcome.WON), (1000, Outcome.TIMED_OUT), (2000, Outcome.TIMED_OUT)])
def test_blue_deadline_and_final_state(elapsed, expected):
    domain, monitor = mission("Blue", 1)
    domain.record_logon("guest", "Kerberos", failure="Denied")
    domain.record_logon("operator", "Kerberos")
    assert monitor.advance(elapsed) == expected
    assert monitor.noise == 0
    assert monitor.results == {"login": True}
    assert monitor.advance(5000) == expected
    assert monitor.remaining_ms == max(0, 1000 - elapsed)
