from pathlib import Path


class SilentLoop:
    def __init__(self) -> None:
        self.volume = (0.0, 0.0)
        self.stopped = False

    def set_volume(self, left: float, right: float, /) -> None:
        self.volume = left, right

    def stop(self) -> None:
        self.stopped = True


class NullBackend:
    def __init__(self) -> None:
        self._levels: dict[str, float] = {}
        self.calls: list[tuple[str, Path] | tuple[str, Path, float, int] | tuple[str, str, float] | tuple[str]] = []

    def load(self, path: Path) -> None:
        self.calls.append(("load", path))

    def play(self, path: Path, *, volume: float = 1.0, loops: int = 0, bus: str | None = None) -> None:
        level = self._levels.get(bus, 1.0) if bus is not None else 1.0
        self.calls.append(("play", path, volume * level, loops))

    def start_loop(self, path: Path) -> SilentLoop:
        self.calls.append(("start_loop", path))
        return SilentLoop()

    def set_bus_volume(self, bus: str, volume: float) -> None:
        self._levels[bus] = volume
        self.calls.append(("set_bus_volume", bus, volume))

    def stop(self, path: Path) -> None:
        self.calls.append(("stop", path))

    def close(self) -> None:
        self.calls.append(("close",))
