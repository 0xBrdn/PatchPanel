from patchpanel.network.switch import Switch


def _table(rows: list[tuple[str, ...]]) -> str:
    widths = [max(map(len, column)) for column in zip(*rows, strict=True)]
    return "\n".join(
        "  ".join(value.ljust(width) for value, width in zip(row, widths, strict=True)).rstrip()
        for row in rows
    )


def show_ip_interface_brief(switch: Switch) -> str:
    rows = [("Interface", "IP-Address", "OK?", "Method", "Status", "Protocol")]
    for port in switch.device.interfaces:
        protocol = "up" if port.admin_up and port.link_up else "down"
        status = protocol if port.admin_up else "administratively down"
        rows.append((port.id, "unassigned", "YES", "unset", status, protocol))
    return _table(rows)


def show_interfaces_status(switch: Switch) -> str:
    rows = [("Port", "Status", "Vlan", "Speed")]
    for port in switch.device.interfaces:
        status = "connected" if port.link_up else "notconnect"
        vlan = switch.access_vlan(port.id)
        rows.append((
            port.id, status if port.admin_up else "disabled",
            "trunk" if vlan is None else str(vlan), str(port.speed_mbps),
        ))
    return _table(rows)
