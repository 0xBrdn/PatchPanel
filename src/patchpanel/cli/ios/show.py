from patchpanel.cli.ios.vpn import config_lines as vpn_config
from patchpanel.cli.ios.vty import config_lines as vty_config
from patchpanel.cli.ios.management import config_lines as management_config
from patchpanel.cli.ios.nat import config_lines as nat_config
from patchpanel.cli.ios.routing import global_config, interface_config
from patchpanel.cli.ios.port_security import security_config_lines
from patchpanel.network.lacp import ChannelMode, MemberState
from patchpanel.network.switch import Switch


def _table(rows: list[tuple[str, ...]]) -> str:
    widths = [max(map(len, column)) for column in zip(*rows, strict=True)]
    return "\n".join(
        "  ".join(value.ljust(width) for value, width in zip(row, widths, strict=True)).rstrip()
        for row in rows
    )


def show_ip_interface_brief(switch: Switch) -> str:
    rows = [("Interface", "IP-Address", "OK?", "Method", "Status", "Protocol")]
    ports = {port.id: port for port in switch.device.interfaces}
    interfaces = {**ports, **{name: ports[sub.parent_id] for name, sub in switch.routing.subinterfaces.items()}}
    for name, port in interfaces.items():
        protocol = "up" if port.admin_up and port.link_up and not switch.is_err_disabled(port.id) else "down"
        status = protocol if port.admin_up else "administratively down"
        address = switch.routing.addresses.get(name)
        rows.append((
            name, str(address.ip) if address else "unassigned", "YES",
            "manual" if address else "unset", status, protocol,
        ))
    return _table(rows)


def show_interfaces_status(switch: Switch) -> str:
    rows = [("Port", "Status", "Vlan", "Speed")]
    for port in switch.device.interfaces:
        status = "connected" if port.link_up else "notconnect"
        if switch.is_err_disabled(port.id):
            status = "err-disabled"
        vlan = switch.access_vlan(port.id)
        rows.append((
            port.id, status if port.admin_up else "disabled",
            "trunk" if vlan is None else str(vlan), str(port.speed_mbps),
        ))
    return _table(rows)


def show_vlan_brief(switch: Switch) -> str:
    members: dict[int, list[str]] = {vlan: [] for vlan in switch.vlans}
    for port in switch.device.interfaces:
        vlan = switch.access_vlan(port.id)
        if vlan is not None:
            members[vlan].append(port.id)
    rows = [("VLAN", "Name", "Status", "Ports")]
    for vlan, name in sorted(switch.vlans.items()):
        rows.append((str(vlan), name, "active", ", ".join(members[vlan])))
    return _table(rows)


def show_mac_address_table(switch: Switch) -> str:
    rows = [("Vlan", "Mac Address", "Type", "Ports")]
    for (vlan, mac), entry in sorted(switch.mac_table.items()):
        digits = mac.replace(":", "")
        dotted = f"{digits[:4]}.{digits[4:8]}.{digits[8:]}"
        rows.append((str(vlan), dotted, "DYNAMIC", entry.port_id))
    return _table(rows)


def show_dot1x_all(switch: Switch) -> str:
    control = "enabled" if switch.system_auth_control else "disabled"
    rows = [("Interface", "Port control", "MAB", "State")]
    for port in switch.device.interfaces:
        mode = "auto" if switch.port_control_auto(port.id) else "force-authorized"
        mab = "enabled" if switch.mab_enabled(port.id) else "disabled"
        rows.append((port.id, mode, mab, switch.dot1x_state(port.id) or "inactive"))
    return f"System authentication control: {control}\n{_table(rows)}"


def show_arp_inspection(switch: Switch) -> str:
    dai = switch.dai
    vlans = ",".join(map(str, sorted(dai.vlans))) or "none"
    rows = [("Interface", "Trust state")]
    for port in switch.device.interfaces:
        rows.append((port.id, "trusted" if port.id in dai.trusted_ports else "untrusted"))
    return f"Inspected VLANs: {vlans}\n{_table(rows)}\nInspection drops: {len(dai.violations)}"


def show_etherchannel_summary(switch: Switch, now: float) -> str:
    channels = switch.port_channels
    flags = {MemberState.BUNDLED: "P", MemberState.WAITING: "I", MemberState.DOWN: "D"}
    rows = [("Group", "Port-channel", "Protocol", "Ports")]
    for group in channels.groups():
        members = [port.id for port in switch.device.interfaces if channels.group(port.id) == group]
        states = [channels.state(port, now) for port in members]
        status = "SU" if MemberState.BUNDLED in states else "SD"
        protocol = "LACP" if members and channels.mode(members[0]) != ChannelMode.ON else "-"
        ports = " ".join(f"{port}({flags[state]})" for port, state in zip(members, states, strict=True))
        rows.append((str(group), f"Po{group}({status})", protocol, ports))
    return _table(rows)


def show_dhcp_snooping(switch: Switch) -> str:
    snooping = switch.dhcp_snooping
    status = "enabled" if snooping.enabled else "disabled"
    vlans = ",".join(map(str, sorted(snooping.vlans))) or "none"
    rows = [("Interface", "Trusted", "Rate limit (pps)")]
    for port in switch.device.interfaces:
        rate = snooping.rate_limit(port.id)
        rows.append((port.id, "yes" if port.id in snooping.trusted_ports else "no", str(rate or "unlimited")))
    return f"DHCP snooping is {status}\nConfigured VLANs: {vlans}\n{_table(rows)}"


def show_dhcp_bindings(switch: Switch, now: float | None) -> str:
    rows = [("MAC address", "IP address", "Expires at (s)", "VLAN", "Interface")]
    for binding in sorted(switch.dhcp_snooping.bindings(now), key=lambda entry: (entry.vlan_id, entry.mac)):
        rows.append((binding.mac, str(binding.address), f"{binding.expires_at:g}", str(binding.vlan_id), binding.port_id))
    return _table(rows) + f"\nTotal bindings: {len(rows) - 1}"


def show_monitor_session(switch: Switch, number: int | None = None) -> str:
    lines = []
    for key, session in sorted(switch.span.sessions.items()):
        if number is None or number == key:
            lines.append(f"Session {key} (local)")
            lines.extend(f"Source: {port} ({direction})" for port, direction in sorted(session.sources.items()))
            lines.append(f"Destination: {session.destination or 'none'}")
    return "\n".join(lines) or "No matching SPAN sessions"


def running_config(switch: Switch, hostname: str) -> str:
    lines = [
        f"hostname {hostname}", *vpn_config(switch.routing.vpn), *vty_config(switch.management.vty),
        *management_config(switch.management), *global_config(switch.routing),
    ]
    for number, session in sorted(switch.span.sessions.items()):
        for port, direction in sorted(session.sources.items()):
            lines.append(f"monitor session {number} source interface {port} {direction}")
        if session.destination:
            lines.append(f"monitor session {number} destination interface {session.destination}")
    snooping = switch.dhcp_snooping
    if switch.dai.vlans:
        lines.append("ip arp inspection vlan " + ",".join(map(str, sorted(switch.dai.vlans))))
    if snooping.enabled:
        lines.append("ip dhcp snooping")
    if snooping.vlans:
        lines.append("ip dhcp snooping vlan " + ",".join(map(str, sorted(snooping.vlans))))
    if switch.system_auth_control:
        lines.append("dot1x system-auth-control")
    for vlan, name in sorted(switch.vlans.items()):
        lines.extend(("!", f"vlan {vlan}", f" name {name}"))
    for port in switch.device.interfaces:
        config = switch.port_vlans(port.id)
        lines.extend(("!", f"interface {port.id}"))
        if (group := switch.port_channels.group(port.id)) is not None:
            lines.append(f" channel-group {group} mode {switch.port_channels.mode(port.id)}")
        lines.extend(interface_config(switch.routing, port.id))
        if port.id in switch.dai.trusted_ports:
            lines.append(" ip arp inspection trust")
        if port.id in snooping.trusted_ports:
            lines.append(" ip dhcp snooping trust")
        if (rate := snooping.rate_limit(port.id)) is not None:
            lines.append(f" ip dhcp snooping limit rate {rate}")
        if config.access_vlan != 1:
            lines.append(f" switchport access vlan {config.access_vlan}")
        if config.native_vlan != 1:
            lines.append(f" switchport trunk native vlan {config.native_vlan}")
        if config.trunk_allowed is not None:
            allowed = ",".join(str(vlan) for vlan in sorted(config.trunk_allowed))
            lines.append(f" switchport trunk allowed vlan {allowed or 'none'}")
        lines.append(" switchport mode trunk" if config.trunk else " switchport mode access")
        lines.extend(security_config_lines(switch.port_security(port.id)))
        if switch.port_control_auto(port.id):
            lines.append(" authentication port-control auto")
        if switch.mab_enabled(port.id):
            lines.append(" mab")
        if not port.admin_up:
            lines.append(" shutdown")
    for group in switch.port_channels.groups():
        lines.extend(("!", f"interface port-channel {group}"))
        if not switch.port_channels.admin_up(group):
            lines.append(" shutdown")
    for name, config in switch.routing.subinterfaces.items():
        lines.extend(("!", f"interface {name}", f" encapsulation dot1Q {config.vlan_id}"))
        lines.extend(interface_config(switch.routing, name))
    nat = nat_config(switch.routing.nat)
    if nat:
        lines.extend(("!", *nat))
    lines.append("end")
    return "\n".join(lines)
