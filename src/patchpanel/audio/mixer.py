from pathlib import Path
from typing import Literal

from patchpanel.audio.backends.base import AudioBackend
from patchpanel.core.settings import Settings


type Category = Literal["sfx", "ambient", "music", "ui"]


class Mixer:
    def __init__(self, backend: AudioBackend, settings: Settings) -> None:
        self.backend = backend
        self.settings = settings
        self._alarm_active = False
        self._levels: dict[Category, float] = {}
        self.refresh()

    def refresh(self) -> None:
        volumes = self.settings.volumes
        for category in ("sfx", "ambient", "music", "ui"):
            level = volumes.master * getattr(volumes, category)
            if category == "music" and self._alarm_active:
                level *= 0.25
            if level != self._levels.get(category, 1.0):
                self.backend.set_bus_volume(category, level)
            self._levels[category] = level

    def bus_volume(self, category: Category) -> float:
        self.refresh()
        return self._levels[category]

    def set_alarm_active(self, active: bool) -> None:
        self._alarm_active = active
        self.refresh()

    def play(self, path: Path, category: Category, gain: float, loops: int) -> None:
        self.refresh()
        self.backend.play(path, volume=gain, loops=loops, bus=category)
