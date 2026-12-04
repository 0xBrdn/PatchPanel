from collections.abc import Mapping
from dataclasses import dataclass
from math import dist, isfinite

from patchpanel.audio.backends.base import LoopChannel
from patchpanel.audio.manifest import SoundBank
from patchpanel.audio.spatial import StereoGain, pan_gain
from patchpanel.core.spatial.grid import Position


@dataclass
class _Layer:
    channel: LoopChannel
    weight: float = 0.0
    stereo: StereoGain = StereoGain(1.0, 1.0)


class Ambience:
    def __init__(self, bank: SoundBank, zones: Mapping[str, Mapping[str, tuple[Position, ...]]],
                 *, fade_seconds: float = 1.0) -> None:
        if not isfinite(fade_seconds) or fade_seconds <= 0:
            raise ValueError("Fade duration must be finite and positive")
        self.bank = bank
        self.zones = zones
        self.fade_seconds = fade_seconds
        self._layers: dict[tuple[str, str], _Layer] = {}

    def update(self, room: str | None, listener: Position, seconds: float) -> None:
        if not isfinite(seconds) or seconds < 0:
            raise ValueError("Elapsed time must be finite and nonnegative")
        targets = self.zones.get(room, {}) if room is not None else {}
        for cue, sources in targets.items():
            key = room, cue
            if key not in self._layers and cue in self.bank.sounds:
                channel = self.bank.backend.start_loop(self.bank.load_variation(cue))
                if channel is not None:
                    self._layers[key] = _Layer(channel)
            if sources and key in self._layers:
                nearest = min(sources, key=lambda source: dist(listener, source))
                gain = 1 / (1 + dist(listener, nearest))
                self._layers[key].stereo = pan_gain(nearest, listener, gain)

        step = seconds / self.fade_seconds
        volumes = self.bank.mixer.settings.volumes
        for key, layer in tuple(self._layers.items()):
            zone, cue = key
            if zone == room and cue in targets:
                layer.weight = min(1.0, layer.weight + step)
            else:
                layer.weight = max(0.0, layer.weight - step)
                if layer.weight == 0:
                    layer.channel.stop()
                    del self._layers[key]
                    continue
            gain = volumes.master * volumes.ambient * self.bank.sounds[cue].gain * layer.weight
            layer.channel.set_volume(gain * layer.stereo.left, gain * layer.stereo.right)

    def close(self) -> None:
        for layer in self._layers.values():
            layer.channel.stop()
        self._layers.clear()
