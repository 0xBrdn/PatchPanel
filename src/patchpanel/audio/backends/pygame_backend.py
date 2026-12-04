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
        self._levels: dict[str, float] = {}
        self._playing: dict[int, tuple[str | None, float, mixer.Sound]] = {}
        self._sounds: dict[Path, mixer.Sound] = {}

    def load(self, path: Path) -> None:
        if path not in self._sounds:
            self._sounds[path] = mixer.Sound(str(path))

    def play(self, path: Path, *, volume: float = 1.0, loops: int = 0, bus: str | None = None) -> None:
        sound = self._sounds[path]
        for index in range(mixer.get_num_channels()):
            channel = mixer.Channel(index)
            if not channel.get_busy():
                level = self._levels.get(bus, 1.0) if bus is not None else 1.0
                channel.play(sound, loops)
                channel.set_volume(volume * level)
                self._playing[index] = bus, volume, sound
                break

    def start_loop(self, path: Path) -> mixer.Channel | None:
        for index in range(mixer.get_num_channels()):
            channel = mixer.Channel(index)
            if not channel.get_busy():
                self._playing.pop(index, None)
                channel.play(self._sounds[path], -1)
                channel.set_volume(0.0, 0.0)
                return channel
        return None

    def set_bus_volume(self, bus: str, volume: float) -> None:
        self._levels[bus] = volume
        for index, (category, gain, sound) in self._playing.items():
            if category == bus and index < mixer.get_num_channels():
                channel = mixer.Channel(index)
                if channel.get_sound() is sound:
                    channel.set_volume(gain * volume)

    def stop(self, path: Path) -> None:
        self._sounds[path].stop()

    def close(self) -> None:
        for sound in self._sounds.values():
            sound.stop()
        self._sounds.clear()
        self._playing.clear()
        if self._owns_mixer:
            mixer.quit()
            self._owns_mixer = False
