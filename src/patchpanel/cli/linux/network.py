from ipaddress import IPv4Network

from patchpanel.cli.linux.parser import Command, CommandResult
from patchpanel.cli.linux.state import ShellState


def macchanger(state: ShellState, command: Command, stdin: str) -> CommandResult:
    if len(command.args) != 2 or command.args[0] not in ("-s", "--show"):
        return CommandResult(stderr="macchanger: expected --show interface\n", exit_code=1)
    name = command.args[1]
    if name not in state.interfaces:
        return CommandResult(stderr=f"macchanger: unknown interface: {name}\n", exit_code=1)
    host, _ = state.interfaces[name]
    return CommandResult(f"Current MAC: {host.mac}\n")


def ip(state: ShellState, command: Command, stdin: str) -> CommandResult:
    lines = []
    args = list(command.args)
    brief = bool(args and args[0] in ("-br", "-brief"))
    stats = bool(args and args[0] in ("-s", "-stats"))
    if brief or stats:
        args.pop(0)
    if stats and (not args or args[0] not in ("link", "l")):
        return CommandResult(stderr="usage: ip -s link [show] [dev NAME]\n", exit_code=1)
    if len(args) >= 2 and args[1] in ("show", "list"):
        args.pop(1)
    if args and args[0] in ("link", "l", "addr", "a", "address") and (brief or args[0] in ("link", "l")):
        link = args[0] in ("link", "l")
        selected = args[1:]
        if selected and selected[0] == "dev":
            selected = selected[1:]
        for name, (host, prefix) in state.interfaces.items():
            if selected and selected != [name]:
                continue
            nic = host.interface
            status = "UP" if nic.admin_up and nic.link_up else "DOWN"
            value = host.mac if link else (f"{host.address}/{prefix}" if host.address else "")
            lines.append(f"{name:<16} {status:<8} {value}")
        if stats:
                frames = state.captures[name].snapshot()
                sent = sum(entry.frame.source_mac == host.mac for entry in frames)
                lines.append(f"    Captured packets: RX {len(frames) - sent}  TX {sent}")
        if selected and not lines:
            return CommandResult(stderr="ip: unknown interface\n", exit_code=1)
    elif tuple(args) in (("a",), ("addr",), ("address",)):
        lines.extend(("1: lo: <LOOPBACK,UP,LOWER_UP> state UNKNOWN", "    inet 127.0.0.1/8 scope host lo"))
        for index, (name, (host, prefix)) in enumerate(state.interfaces.items(), 2):
            nic = host.interface
            active = nic.admin_up and nic.link_up
            flags = ["BROADCAST", "MULTICAST"]
            if nic.admin_up:
                flags.append("UP")
            if active:
                flags.append("LOWER_UP")
            lines.append(f"{index}: {name}: <{','.join(flags)}> state {'UP' if active else 'DOWN'}")
            lines.append(f"    link/ether {host.mac}")
            if host.address is not None:
                lines.append(f"    inet {host.address}/{prefix} scope global {name}")
    elif tuple(args) in (("r",), ("route",)):
        for name, (host, prefix) in state.interfaces.items():
            if host.address is None or not host.interface.admin_up or not host.interface.link_up:
                continue
            if host.lease and host.lease.gateway:
                lines.append(f"default via {host.lease.gateway} dev {name} proto dhcp")
            network = IPv4Network((host.address, prefix), strict=False)
            lines.append(f"{network} dev {name} proto kernel scope link src {host.address}")
    elif tuple(args) in (("neigh",), ("neighbor",)):
        for name, (host, _) in state.interfaces.items():
            for address, mac in sorted(host.arp_cache.items()):
                lines.append(f"{address} dev {name} lladdr {mac} REACHABLE")
    else:
        return CommandResult(stderr="ip: expected address, route, or neigh\n", exit_code=1)
    return CommandResult("".join(line + "\n" for line in lines))


def ss(state: ShellState, command: Command, stdin: str) -> CommandResult:
    flags = set()
    for arg in command.args:
        if not arg.startswith("-") or len(arg) == 1 or set(arg[1:]) - set("tulnp"):
            return CommandResult(stderr=f"ss: invalid option: {arg}\n", exit_code=1)
        flags.update(arg[1:])
    header = "Netid State Recv-Q Send-Q Local Address:Port Peer Address:Port"
    lines = [header + (" Process" if "p" in flags else "")]
    protocols = flags & {"t", "u"}
    for listener in state.active_listeners():
        if "l" not in flags or (protocols and listener.protocol[0] not in protocols):
            continue
        status = "LISTEN" if listener.protocol == "tcp" else "UNCONN"
        line = f"{listener.protocol} {status} 0 0 {listener.address}:{listener.port} 0.0.0.0:*"
        if "p" in flags:
            line += f' users:(("{listener.process}",pid={listener.pid}))'
        lines.append(line)
    return CommandResult("\n".join(lines) + "\n")
