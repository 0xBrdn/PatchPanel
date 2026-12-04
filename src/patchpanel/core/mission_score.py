from dataclasses import dataclass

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

    @property
    def team_percent(self) -> int:
        return max(0, self.percent - self.alert_fatigue)


def score_mission(monitor: MissionMonitor) -> MissionScore:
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
    return MissionScore(monitor.outcome, monitor.role, objectives, completed, round(100 * completed / total),
                        posture, monitor.alert_fatigue)
