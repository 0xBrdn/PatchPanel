from collections.abc import Callable
from dataclasses import dataclass, field
from enum import IntEnum, auto


class Layer(IntEnum):
    FLOOR = auto()
    DECALS = auto()
    OBJECTS = auto()
    ACTORS = auto()
    OVERLAYS = auto()
    LIGHTING = auto()
    HUD = auto()


@dataclass(frozen=True)
class DrawCommand:
    layer: Layer
    name: str
    draw: Callable[[], object] = field(repr=False, compare=False)
    y: float = 0


class DrawBuffer:
    def __init__(self) -> None:
        self._commands: list[DrawCommand] = []

    def add(self, layer: Layer, name: str, draw: Callable[[], object], *, y: float = 0) -> None:
        self._commands.append(DrawCommand(layer, name, draw, y))

    def ordered(self) -> list[DrawCommand]:
        return sorted(self._commands, key=lambda cmd: (cmd.layer, cmd.y if cmd.layer == Layer.OBJECTS else 0))

    def render(self) -> None:
        for command in self.ordered():
            command.draw()
