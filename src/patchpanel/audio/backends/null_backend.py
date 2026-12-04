from pathlib import Path


class NullBackend:
    def __init__(self) -> None:
        self.calls: list[tuple[str, Path] | tuple[str, Path, float, int] | tuple[str]] = []

    def load(self, path: Path) -> None:
        self.calls.append(("load", path))

    def play(self, path: Path, *, volume: float = 1.0, loops: int = 0) -> None:
        self.calls.append(("play", path, volume, loops))

    def stop(self, path: Path) -> None:
        self.calls.append(("stop", path))

    def close(self) -> None:
        self.calls.append(("close",))
