"""Read-only local interface and chassis details for the simulated IOS console."""
from datetime import timedelta

from patchpanel.cli.ios.show import show_vlan_brief, show_interfaces_status
from patchpanel.network.switch import Switch


COMMANDS = ("show version", "show clock", "show inventory", "show interfaces",
            "show interfaces trunk", "show interfaces switchport", "show vlan", "show vlan id <vlan>")


def inspect(switch: Switch, hostname: str, tokens: tuple[str, ...], elapsed: float) -> str | None:
    command = " ".join(tokens)
    ports = switch.device.interfaces
    age = timedelta(seconds=int(elapsed))
    if command == "show version":
        return (f"PatchPanel Virtual Network OS, Version 3\n{hostname} uptime is {age}\n"
                f"{len(ports)} Ethernet interfaces\n{len(switch.vlans)} active VLANs")
    if command == "show clock":
        return f"{age} since simulation start"
    if command == "show inventory":
        return f'NAME: "{switch.device.id}", DESCR: "Virtual {switch.device.kind}"\nPID: PP-{len(ports)}P'
    if command == "show interfaces":
        return show_interfaces_status(switch)
    if command == "show vlan":
        return show_vlan_brief(switch)
    if tokens[:3] == ("show", "vlan", "id"):
        vlan = int(tokens[3])
        if vlan not in switch.vlans:
            return f"% VLAN {vlan} not found"
        rows = show_vlan_brief(switch).splitlines()
        return "\n".join([rows[0], *(line for line in rows[1:] if line.split()[0] == str(vlan))])
    if tokens[:2] != ("show", "interfaces") or tokens[2] == "status":
        return None
    blocks = []
    for port in ports:
        if tokens[2] not in ("trunk", "switchport", port.id.lower()):
            continue
        config = switch.port_vlans(port.id)
        if tokens[2] == "trunk" and not config.trunk:
            continue
        up = port.link_up and port.admin_up and not switch.is_err_disabled(port.id)
        state = ("up" if up else "down") if port.admin_up else "administratively down"
        mode = "trunk" if config.trunk else "access"
        allowed = "all" if config.trunk_allowed is None else ",".join(map(str, sorted(config.trunk_allowed)))
        blocks.append(
            f"{port.id} is {state}, line protocol is {'up' if up else 'down'}\n"
            f"  Bandwidth {port.speed_mbps} Mb/s\n  Administrative Mode: {mode}\n"
            f"  Access Mode VLAN: {config.access_vlan}\n  Trunking Native Mode VLAN: {config.native_vlan}\n"
            f"  Trunking VLANs Enabled: {allowed}"
        )
    return "\n".join(blocks) or "No trunk interfaces."
