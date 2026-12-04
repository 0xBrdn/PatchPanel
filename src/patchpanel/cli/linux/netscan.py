from ipaddress import IPv4Network

from patchpanel.cli.linux.parser import Command, CommandResult
from patchpanel.cli.linux.state import ShellState


def _ports(value: str) -> set[int]:
    ports = set()
    for item in value.split(","):
        first, dash, last = item.partition("-")
        if not first.isascii() or not first.isdecimal() or (dash and not (last.isascii() and last.isdecimal())):
            raise ValueError("invalid port selection")
        start = int(first)
        end = int(last) if dash else start
        if not 1 <= start <= end <= 65535:
            raise ValueError("expected ports between 1 and 65535")
        ports.update(range(start, end + 1))
    return ports


def netscan(state: ShellState, command: Command, stdin: str) -> CommandResult:
    """Report host and listener state from the visible simulated peers."""
    hosts_only = False
    ports = None
    target = None
    args = iter(command.args)
    try:
        for arg in args:
            if arg == "-sn":
                hosts_only = True
            elif arg == "-p":
                ports = _ports(next(args, ""))
            elif target is None and not arg.startswith("-"):
                target = IPv4Network(arg, strict=False)
            else:
                raise ValueError("unexpected argument")
        if target is None or (hosts_only and ports is not None):
            raise ValueError("expected [-sn | -p ports] IPv4-address-or-prefix")
    except ValueError as error:
        return CommandResult(stderr=f"{command.name}: {error}\n", exit_code=2)

    hosts = {}
    online = any(nic.interface.admin_up and nic.interface.link_up and nic.address is not None
                 for nic, _ in state.interfaces.values())
    for peer in (state, *state.reachable_peers()) if online else ():
        for nic, _ in peer.interfaces.values():
            if nic.interface.admin_up and nic.interface.link_up and nic.address is not None and nic.address in target:
                hosts[nic.address] = peer
    lines = []
    for address, peer in sorted(hosts.items()):
        lines.append(f"{peer.hostname} ({address}) is up")
        if hosts_only:
            continue
        listeners = {
            (listener.port, listener.protocol)
            for listener in peer.active_listeners()
            if (listener.address.is_unspecified or listener.address == address)
            and (ports is None or listener.port in ports)
        }
        lines.extend(f"  {port}/{protocol} open" for port, protocol in sorted(listeners))
    lines.append(f"{len(hosts)} {'host' if len(hosts) == 1 else 'hosts'} up")
    return CommandResult("\n".join(lines) + "\n")
