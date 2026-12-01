from dataclasses import dataclass

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.parser import match_command
from patchpanel.cli.ios.prompt import render_prompt
from patchpanel.cli.ios.show import (
    show_interfaces_status,
    show_ip_interface_brief,
    show_mac_address_table,
    show_vlan_brief,
)
from patchpanel.network.switch import Switch


_SUBMODE_EXITS: dict[str, IosMode | None] = {"exit": IosMode.CONFIG, "end": IosMode.PRIV}
_SHOW = {
    "show interfaces status": show_interfaces_status,
    "show ip interface brief": show_ip_interface_brief,
    "show mac address-table": show_mac_address_table,
    "show vlan brief": show_vlan_brief,
}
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
    switch: Switch | None = None

    @property
    def prompt(self) -> str:
        return render_prompt(self.hostname, self.mode) if self.mode is not None else ""

    def execute(self, line: str) -> str | None:
        if self.mode is None:
            raise RuntimeError("IOS session is closed")
        transitions = _TRANSITIONS[self.mode]
        if self.switch is not None and self.mode in (IosMode.USER, IosMode.PRIV):
            command = " ".join(match_command(line, (*transitions, *_SHOW)))
            if command in _SHOW:
                return _SHOW[command](self.switch)
        else:
            command = " ".join(match_command(line, transitions))
        self.mode = transitions[command]
        return None
