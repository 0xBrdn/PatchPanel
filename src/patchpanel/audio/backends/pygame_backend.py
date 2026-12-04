from pathlib import Path

from pygame import error, mixer


class MixerUnavailable(RuntimeError):
    pass


class PygameMixerBackend:
    def __init__(self) -> None:
        try:
            self._owns_mixer = mixer.get_init() is None
            if self._owns_mixer:
                mixer.init()
        except (error, NotImplementedError) as exc:
            raise MixerUnavailable(str(exc)) from exc
        self._sounds: dict[Path, mixer.Sound] = {}

    def load(self, path: Path) -> None:
        if path not in self._sounds:
            self._sounds[path] = mixer.Sound(str(path))

    def play(self, path: Path, *, volume: float = 1.0, loops: int = 0) -> None:
        sound = self._sounds[path]
        channel = mixer.find_channel()
        if channel is not None:
            channel.set_volume(volume)
            channel.play(sound, loops)

    def stop(self, path: Path) -> None:
        self._sounds[path].stop()

    def close(self) -> None:
        for sound in self._sounds.values():
            sound.stop()
        self._sounds.clear()
        if self._owns_mixer:
            mixer.quit()
            self._owns_mixer = False
