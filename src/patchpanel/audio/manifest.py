from math import isfinite
from pathlib import Path
from typing import Self

import msgspec

from patchpanel.audio.backends.base import AudioBackend
from patchpanel.audio.mixer import Category, Mixer
from patchpanel.core.settings import Settings
from patchpanel.core.assets import NonBlank, load_asset_catalog
from patchpanel.core.loader import SchemaError
from patchpanel.core.rng import RandomStreams


class Sound(msgspec.Struct, frozen=True, forbid_unknown_fields=True):
    id: NonBlank
    category: Category
    files: tuple[NonBlank, ...]
    gain: float = 1.0

    def __post_init__(self) -> None:
        if not self.files or len(set(self.files)) != len(self.files):
            raise ValueError("A sound requires a nonempty pool of distinct files")
        if not isfinite(self.gain) or not 0 <= self.gain <= 1:
            raise ValueError("Sound gain must be between zero and one")


class SoundBank:
    def __init__(self, backend: AudioBackend, root: Path, sounds: dict[str, Sound], *, seed: int,
                 settings: Settings | None = None) -> None:
        self.backend = backend
        self.mixer = Mixer(backend, settings or Settings())
        self.root = root
        self.sounds = sounds
        self._random = RandomStreams(seed)
        self._previous: dict[str, str] = {}
        self._loaded: set[Path] = set()

    @classmethod
    def from_manifest(cls, path: Path, backend: AudioBackend, *, seed: int = 0,
                      settings: Settings | None = None) -> Self:
        data, assets = load_asset_catalog(path, allow_missing_sprites=True)
        try:
            entries = msgspec.convert(data.get("sounds", []), tuple[Sound, ...])
        except ValueError as error:
            raise SchemaError(f"{path}: {error}") from error
        sounds: dict[str, Sound] = {}
        for sound in entries:
            if sound.id in sounds:
                raise SchemaError(f"{path}: duplicate sound ID {sound.id!r}")
            for name in sound.files:
                if name not in assets:
                    raise SchemaError(f"{path}: unregistered sound file {name!r}")
            sounds[sound.id] = sound
        return cls(backend, path.parent.resolve(), sounds, seed=seed, settings=settings)

    def play(self, sound_id: str, *, loops: int = 0, gain: float = 1.0) -> Path:
        sound = self.sounds[sound_id]
        if not 0 <= gain <= 1:
            raise ValueError("Playback gain must be between zero and one")
        path = self.load_variation(sound_id)
        self.mixer.play(path, sound.category, sound.gain * gain, loops)
        return path

    def load_variation(self, sound_id: str) -> Path:
        sound = self.sounds[sound_id]
        choices = sound.files
        if len(choices) > 1:
            choices = tuple(name for name in choices if name != self._previous.get(sound_id))
        name = self._random.stream(sound_id).choice(choices)
        path = self.root / name
        if path not in self._loaded:
            self.backend.load(path)
            self._loaded.add(path)
        self._previous[sound_id] = name
        return path
