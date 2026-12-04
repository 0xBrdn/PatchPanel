import pytest

from patchpanel.ad.domain import Domain
from patchpanel.ad.events import EventId
from patchpanel.core.detection.level import DetectionLevelChanged, DetectionMeter, DetectionTier
from patchpanel.core.events import AlertRaised, EventBus
from patchpanel.core.mission import DirectoryEvent, MissionState
from patchpanel.core.mission_monitor import MissionMonitor, Outcome
from patchpanel.core.topology import World


def test_detection_thresholds_round_down_and_saturate() -> None:
    events = EventBus()
    changes: list[DetectionLevelChanged] = []
    events.subscribe(DetectionLevelChanged, changes.append)
    meter = DetectionMeter(200, events)
    for points in (1, 98, 1, 99, 2, 5):
        meter.add_noise(points)
    assert meter.noise == 200
    assert changes == [
        DetectionLevelChanged(0, 49, DetectionTier.NORMAL),
        DetectionLevelChanged(49, 50, DetectionTier.ELEVATED),
        DetectionLevelChanged(50, 99, DetectionTier.ELEVATED),
        DetectionLevelChanged(99, 100, DetectionTier.LOCKDOWN),
    ]
    with pytest.raises(ValueError):
        meter.add_noise(-1)


def test_radio_and_legacy_noise_share_the_red_detection_limit() -> None:
    domain = Domain("lab")
    world = World([])
    monitor = MissionMonitor([DirectoryEvent("login", "lab", EventId.LOGON, "operator")],
                             MissionState(world, domains={"lab": domain}), duration_ms=1000,
                             role="Red", detection_limit=2)
    world.cabling.events.publish(AlertRaised("lee", "noise", "lab", (0, 0), 0))
    assert (monitor.noise, monitor.detection.level) == (1, 50)
    domain.record_logon("guest", "Kerberos", failure="Denied")
    assert monitor.advance(0) == Outcome.DETECTED
    assert monitor.detection.tier == DetectionTier.LOCKDOWN


def test_blue_lockdown_does_not_end_the_mission() -> None:
    world = World([])
    monitor = MissionMonitor([DirectoryEvent("login", "lab", EventId.LOGON, "operator")],
                             MissionState(world, domains={"lab": Domain("lab")}), duration_ms=1000,
                             role="Blue", detection_limit=1)
    world.cabling.events.publish(AlertRaised("lee", "noise", "lab", (0, 0), 0))
    assert monitor.detection.tier == DetectionTier.LOCKDOWN
    assert monitor.advance(0) == Outcome.RUNNING


def test_tool_profile_feeds_the_mission_meter() -> None:
    from patchpanel.cli.linux.parser import LinuxShell
    from patchpanel.cli.linux.state import ShellState
    from patchpanel.core.detection.tool_noise import ToolObserved

    world = World([])
    events = world.cabling.events
    observed: list[ToolObserved] = []
    events.subscribe(ToolObserved, observed.append)
    monitor = MissionMonitor([DirectoryEvent("login", "lab", EventId.LOGON, "operator")],
                             MissionState(world, domains={"lab": Domain("lab")}), duration_ms=1000,
                             role="Red", detection_limit=2)
    shell = LinuxShell(ShellState("operator", "desk", events=events))
    shell.execute("pwd")
    assert monitor.noise == 0
    shell.execute("smbclient.py //files/reports -c ls")
    event, = observed
    assert (event.host, event.tool) == ("desk", "smbclient.py")
    assert monitor.detection.noise == 2
    assert monitor.advance(0) == Outcome.DETECTED
