from dataclasses import replace

from patchpanel.core.world import NetworkInterface
from patchpanel.network.port_security import PortSecurity, ViolationMode
from patchpanel.network.switch import Switch


CONFIG_COMMANDS = (
    "switchport port-security",
    "no switchport port-security",
    "switchport port-security maximum <count>",
    "switchport port-security violation shutdown",
    "switchport port-security violation restrict",
    "switchport port-security mac-address sticky",
    "no switchport port-security mac-address sticky",
)


def configure_port_security(switch: Switch, port_id: str, tokens: tuple[str, ...]) -> None:
    config = switch.port_security(port_id)
    enabled = tokens[0] != "no"
    options = tokens[tokens.index("port-security") + 1:]
    if not options:
        config = replace(config, enabled=enabled)
    elif options[0] == "maximum":
        if not options[1].isascii() or not options[1].isdecimal():
            raise ValueError("Maximum MAC count must be a positive integer")
        config = replace(config, max_mac=int(options[1]))
    elif options[0] == "violation":
        config = replace(config, violation_mode=ViolationMode(options[1]))
    else:
        config = replace(config, sticky=enabled)
    switch.set_port_security(port_id, config)


def security_config_lines(config: PortSecurity) -> list[str]:
    lines = []
    if config.enabled:
        lines.append(" switchport port-security")
    if config.max_mac != 1:
        lines.append(f" switchport port-security maximum {config.max_mac}")
    if config.violation_mode != ViolationMode.SHUTDOWN:
        lines.append(f" switchport port-security violation {config.violation_mode}")
    if config.sticky:
        lines.append(" switchport port-security mac-address sticky")
    return lines


def show_port_security(switch: Switch, port: NetworkInterface) -> str:
    config = switch.port_security(port.id)
    if switch.is_err_disabled(port.id):
        status = "Secure-shutdown"
    elif config.enabled and port.admin_up and port.link_up:
        status = "Secure-up"
    else:
        status = "Secure-down"
    return "\n".join((
        f"Interface: {port.id}",
        f"Port Security: {'Enabled' if config.enabled else 'Disabled'}",
        f"Port Status: {status}",
        f"Violation Mode: {config.violation_mode}",
        f"Maximum MAC Addresses: {config.max_mac}",
        f"Sticky Learning: {'Enabled' if config.sticky else 'Disabled'}",
        f"Security Violation Count: {switch.violation_count(port.id)}",
    ))
