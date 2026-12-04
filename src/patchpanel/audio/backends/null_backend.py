from pathlib import Path


class NullBackend:
    def __init__(self) -> None:
        self._levels: dict[str, float] = {}
        self.calls: list[tuple[str, Path] | tuple[str, Path, float, int] | tuple[str, str, float] | tuple[str]] = []

    def load(self, path: Path) -> None:
        self.calls.append(("load", path))

    def play(self, path: Path, *, volume: float = 1.0, loops: int = 0, bus: str | None = None) -> None:
        level = self._levels.get(bus, 1.0) if bus is not None else 1.0
        self.calls.append(("play", path, volume * level, loops))

    def set_bus_volume(self, bus: str, volume: float) -> None:
        self._levels[bus] = volume
        self.calls.append(("set_bus_volume", bus, volume))

    def stop(self, path: Path) -> None:
        self.calls.append(("stop", path))

    def close(self) -> None:
        self.calls.append(("close",))
