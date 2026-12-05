from collections.abc import Sequence
from dataclasses import dataclass

from patchpanel.core.detection.incidents import GuardActivity
from patchpanel.core.events import AlertRaised
from patchpanel.siem.correlation import Incident
from patchpanel.core.mission_monitor import MissionMonitor, Outcome


@dataclass(frozen=True)
class MissionScore:
    outcome: Outcome
    role: str
    objectives: tuple[tuple[str, bool], ...]
    completed: int
    percent: int
    posture: str
    alert_fatigue: int = 0

    stealth_percent: int = 100
    timeline: tuple[tuple[float, str], ...] = ()

    @property
    def fatigue_rating(self) -> str:
        if self.alert_fatigue == 0:
            return "None"
        return "Low" if self.alert_fatigue < 3 else "High"

    @property
    def team_percent(self) -> int:
        return max(0, self.percent - self.alert_fatigue)


def score_mission(monitor: MissionMonitor, incidents: Sequence[Incident] = ()) -> MissionScore:
    if monitor.outcome == Outcome.RUNNING:
        raise ValueError("A mission must finish before it can be scored")
    objectives = tuple(monitor.results.items())
    completed = sum(met for _, met in objectives)
    total = len(objectives)
    defended = completed if monitor.role == "Blue" else total - completed
    posture = "Mixed"
    if defended == total:
        posture = "Strong"
    elif defended == 0:
        posture = "Weak"
    world = monitor.state.world
    timeline = [(d.trigger.timestamp, f"{i.entity} · {d.rule_id} · {i.severity.value}")
                for i in incidents for d in i.timeline]
    for entry in world.incidents.entries:
        event = entry.activity
        if isinstance(event, AlertRaised):
            detail = f"{event.witness_id} · {event.trigger}"
        elif isinstance(event, GuardActivity):
            detail = f"{event.guard_id} · {event.action.value}"
        else:
            detail = f"{event.camera_id} · Heartbeat lost"
        timeline.append((entry.tick * world.clock.tick_seconds, f"{event.room_id} · {detail}"))
    timeline.sort(key=lambda item: item[0])
    return MissionScore(monitor.outcome, monitor.role, objectives, completed, round(100 * completed / total),
                        posture, monitor.alert_fatigue, 100 - monitor.detection.level, tuple(timeline))
