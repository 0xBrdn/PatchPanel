from dataclasses import dataclass, field

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.parser import complete_line, match_command, tokenize
from patchpanel.cli.ios.prompt import render_prompt
from patchpanel.cli.ios.show import (
    show_interfaces_status,
    show_ip_interface_brief,
    show_mac_address_table,
    show_vlan_brief,
)
from patchpanel.network.switch import Switch
from patchpanel.core.cabling import Cabling, PortRef
from patchpanel.core.world import NetworkInterface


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
    cabling: Cabling | None = None
    selected_interface: NetworkInterface | None = field(default=None, init=False)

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
        elif self.switch is not None and self.mode in (IosMode.CONFIG, IosMode.CONFIG_IF):
            ports = {port.id.lower(): port for port in self.switch.device.interfaces}
            commands = [*transitions, *(f"interface {name}" for name in ports)]
            if self.selected_interface is not None:
                commands.extend(("shutdown", "no shutdown"))
            words = tokenize(line)
            if len(words) == 2 and "interface".startswith(words[0].lower()):
                line = complete_line(line.rstrip(), ["interface <interface>"], ports)
            tokens = match_command(line, commands)
            if tokens[0] == "interface":
                self.selected_interface = ports[tokens[1]]
                self.mode = IosMode.CONFIG_IF
                return None
            command = " ".join(tokens)
            if command in ("shutdown", "no shutdown") and self.selected_interface is not None:
                admin_up = command == "no shutdown"
                if self.cabling is None:
                    self.selected_interface.admin_up = admin_up
                else:
                    port = PortRef(self.switch.device.id, self.selected_interface.id)
                    self.cabling.set_interface_admin_up(port, admin_up)
                return None
        else:
            command = " ".join(match_command(line, transitions))
        self.mode = transitions[command]
        self.selected_interface = None
        return None
