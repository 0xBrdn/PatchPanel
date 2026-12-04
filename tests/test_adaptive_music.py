from pathlib import Path

from patchpanel.audio.backends.null_backend import NullBackend, SilentLoop
from patchpanel.audio.manifest import Sound, SoundBank
from patchpanel.audio.music import AdaptiveMusic, MusicState
from patchpanel.core.detection.level import DetectionLevelChanged, DetectionTier
from patchpanel.core.events import EventBus
from patchpanel.siem.correlation import Severity
from patchpanel.siem.triage import IncidentSeverityChanged


def test_music_crossfades_on_bars_without_restarting_stems(tmp_path: Path) -> None:
    channels: dict[str, SilentLoop] = {}

    class RecordingBackend(NullBackend):
        def start_loop(self, path: Path) -> SilentLoop:
            assert path.name not in channels
            channels[path.name] = super().start_loop(path)
            return channels[path.name]

    sounds = {name: Sound(name, "music", (name,)) for name in (f"music_{state}" for state in MusicState)}
    bank = SoundBank(RecordingBackend(), tmp_path, sounds, seed=1)
    events = EventBus()
    music = AdaptiveMusic(bank, events, bar_ms=1000)
    events.publish(DetectionLevelChanged(0, 60, DetectionTier.ELEVATED))
    music.update(999)
    assert music.state == MusicState.EXPLORE
    music.update(1)
    assert music.state == MusicState.TENSION
    assert channels["music_tension"].volume == (0, 0)
    music.update(500)
    assert channels["music_tension"].volume == (0.5, 0.5)
    assert channels["music_explore"].volume == (1, 1)
    events.publish(IncidentSeverityChanged("lab", 1, None, Severity.HIGH))
    events.publish(DetectionLevelChanged(60, 0, DetectionTier.NORMAL))
    music.update(1000)
    assert music.state == MusicState.CRITICAL
    assert channels["music_critical"].volume == (0.5, 0.5)
    assert channels["music_explore"].volume == (0.5, 0.5)
    bank.mixer.set_alarm_active(True)
    music.update(0)
    assert channels["music_critical"].volume == (0.125, 0.125)
    music.update(500)
    assert music.state == MusicState.CALM_AFTER
    music.update(2000)
    assert music.state == MusicState.EXPLORE
    assert channels["music_explore"].volume == (0.25, 0.25)
    music.close()
    assert all(channel.stopped for channel in channels.values())
