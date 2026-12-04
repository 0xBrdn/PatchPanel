from enum import StrEnum

from patchpanel.audio.backends.base import LoopChannel
from patchpanel.audio.manifest import SoundBank
from patchpanel.core.detection.level import DetectionLevelChanged, DetectionTier
from patchpanel.core.events import EventBus
from patchpanel.siem.correlation import Severity
from patchpanel.siem.triage import IncidentSeverityChanged


class MusicState(StrEnum):
    EXPLORE = "explore"
    TENSION = "tension"
    CRITICAL = "critical"
    CALM_AFTER = "calm_after"


_LAYERS = {
    MusicState.EXPLORE: (MusicState.EXPLORE,),
    MusicState.TENSION: (MusicState.EXPLORE, MusicState.TENSION),
    MusicState.CRITICAL: (MusicState.TENSION, MusicState.CRITICAL),
    MusicState.CALM_AFTER: (MusicState.EXPLORE, MusicState.CALM_AFTER),
}


class AdaptiveMusic:
    def __init__(self, bank: SoundBank, events: EventBus, *, tier: DetectionTier = DetectionTier.NORMAL,
                 bar_ms: int = 2000) -> None:
        if type(bar_ms) is not int or bar_ms <= 0:
            raise ValueError("Bar duration must be a positive number of milliseconds")
        self.bank = bank
        self.events = events
        self.bar_ms = bar_ms
        self.state = MusicState.EXPLORE
        self._previous = self.state
        self._phase = 0
        self._tier = tier
        self._incident: Severity | None = None
        self._channels: dict[MusicState, LoopChannel] = {}
        try:
            for stem in MusicState:
                cue = f"music_{stem}"
                if cue in bank.sounds:
                    channel = bank.backend.start_loop(bank.load_variation(cue))
                    if channel is not None:
                        self._channels[stem] = channel
            self._mix()
        except Exception:
            self.close()
            raise
        events.subscribe(DetectionLevelChanged, self._on_detection)
        events.subscribe(IncidentSeverityChanged, self._on_incident)

    def _on_detection(self, event: DetectionLevelChanged) -> None:
        self._tier = event.tier

    def _on_incident(self, event: IncidentSeverityChanged) -> None:
        if self._incident != Severity.HIGH:
            self._incident = event.severity

    def _next_bar(self) -> None:
        self._previous = self.state
        if self._tier == DetectionTier.LOCKDOWN or self._incident == Severity.HIGH:
            self.state = MusicState.CRITICAL
        elif self._tier == DetectionTier.ELEVATED or self._incident == Severity.MEDIUM:
            self.state = MusicState.TENSION
        elif self.state in (MusicState.TENSION, MusicState.CRITICAL):
            self.state = MusicState.CALM_AFTER
        else:
            self.state = MusicState.EXPLORE
        self._incident = None

    def update(self, elapsed_ms: int) -> None:
        if type(elapsed_ms) is not int or elapsed_ms < 0:
            raise ValueError("Elapsed time must be a nonnegative number of milliseconds")
        bars, self._phase = divmod(self._phase + elapsed_ms, self.bar_ms)
        for _ in range(bars):
            self._next_bar()
        self._mix()

    def _mix(self) -> None:
        level = self.bank.mixer.bus_volume("music")
        fraction = self._phase / self.bar_ms
        for stem, channel in self._channels.items():
            before = int(stem in _LAYERS[self._previous])
            after = int(stem in _LAYERS[self.state])
            gain = level * self.bank.sounds[f"music_{stem}"].gain * (before + (after - before) * fraction)
            channel.set_volume(gain, gain)

    def close(self) -> None:
        self.events.unsubscribe(self._on_detection)
        self.events.unsubscribe(self._on_incident)
        for channel in self._channels.values():
            channel.stop()
        self._channels.clear()
