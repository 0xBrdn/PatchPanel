from dataclasses import dataclass, replace
from typing import Self


@dataclass(frozen=True)
class Gadget:
    id: str
    uses: int | None = None
    battery: int | None = None
    detectable: bool = True

    def __post_init__(self) -> None:
        for value in (self.uses, self.battery):
            if value is not None and (type(value) is not int or value < 0):
                raise ValueError("Gadget uses and battery must be nonnegative whole units")

    def consume(self) -> Self | None:
        """Spend one use and one battery unit where a finite supply is configured."""
        if self.uses == 0 or self.battery == 0:
            return None
        return replace(self, uses=None if self.uses is None else self.uses - 1,
                       battery=None if self.battery is None else self.battery - 1)


@dataclass(frozen=True)
class RogueImplant(Gadget):
    """The original inventory implant."""


@dataclass(frozen=True)
class BlankCard:
    id: str
