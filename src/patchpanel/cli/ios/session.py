from dataclasses import dataclass

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.parser import match_command
from patchpanel.cli.ios.prompt import render_prompt


_SUBMODE_EXITS: dict[str, IosMode | None] = {"exit": IosMode.CONFIG, "end": IosMode.PRIV}
_TRANSITIONS: dict[IosMode, dict[str, IosMode | None]] = {
    IosMode.USER: {"enable": IosMode.PRIV, "exit": None},
    IosMode.PRIV: {"disable": IosMode.USER, "configure terminal": IosMode.CONFIG, "exit": None},
    IosMode.CONFIG: {"exit": IosMode.PRIV, "end": IosMode.PRIV},
    IosMode.CONFIG_IF: _SUBMODE_EXITS,
    IosMode.CONFIG_VLAN: _SUBMODE_EXITS,
    IosMode.CONFIG_ROUTER: _SUBMODE_EXITS,
}


@dataclass
class IosSession:
    hostname: str
    mode: IosMode | None = IosMode.USER

    @property
    def prompt(self) -> str:
        return render_prompt(self.hostname, self.mode) if self.mode is not None else ""

    def execute(self, line: str) -> None:
        if self.mode is None:
            raise RuntimeError("IOS session is closed")
        transitions = _TRANSITIONS[self.mode]
        command = match_command(line, transitions)
        self.mode = transitions[" ".join(command)]
