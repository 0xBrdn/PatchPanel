from ipaddress import IPv4Network

from patchpanel.cli.linux.parser import Command, CommandResult
from patchpanel.cli.linux.state import ShellState
from patchpanel.network.iptables import Chain, Verdict
from patchpanel.network.ufw import UfwRule


_SERVICES = {"ssh": (22, "tcp"), "http": (80, "tcp"), "https": (443, "tcp"), "dns": (53, None)}


def _rule(action: str, args: tuple[str, ...]) -> UfwRule:
    chain = Chain.INPUT
    if args[:1] in (("in",), ("out",)):
        chain = Chain.OUTPUT if args[0] == "out" else Chain.INPUT
        args = args[1:]
    source = IPv4Network("0.0.0.0/0")
    if args[:1] == ("from",) and len(args) >= 2:
        if args[1] != "any":
            source = IPv4Network(args[1], strict=False)
        args = args[2:]
        if not args:
            return UfwRule(Verdict.ACCEPT if action == "allow" else Verdict.DROP, chain, source)
        if args[:3] != ("to", "any", "port"):
            raise ValueError("Expected to any port after source")
        args = args[3:]
    if len(args) == 3 and args[1] == "proto":
        args = (f"{args[0]}/{args[2]}",)
    if len(args) != 1:
        raise ValueError("Expected a port or service")
    name, slash, protocol = args[0].partition("/")
    if slash and protocol not in ("tcp", "udp"):
        raise ValueError("Expected tcp or udp")
    if name in _SERVICES:
        port, default_protocol = _SERVICES[name]
    elif name.isascii() and name.isdecimal() and 1 <= int(name) <= 65535:
        port, default_protocol = int(name), None
    else:
        raise ValueError("Invalid port or service")
    return UfwRule(Verdict.ACCEPT if action == "allow" else Verdict.DROP, chain, source, port,
                   protocol or default_protocol)


def ufw(state: ShellState, command: Command, stdin: str) -> CommandResult:
    if state.user != "root":
        return CommandResult(stderr="ufw: permission denied\n", exit_code=1)
    firewall = state.ufw
    args = command.args
    if args == ("enable",):
        firewall.enable()
        return CommandResult("Firewall is active\n")
    if args in (("status",), ("status", "numbered")):
        if not firewall.enabled:
            return CommandResult("Status: inactive\n")
        lines = ["Status: active", "To  Action  From"]
        for index, rule in enumerate(firewall.rules, 1):
            target = str(rule.port) if rule.port is not None else "Anywhere"
            if rule.protocol:
                target += "/" + rule.protocol
            action = "ALLOW" if rule.target == Verdict.ACCEPT else "DENY"
            source = str(rule.source) if rule.source.prefixlen else "Anywhere"
            number = f"[{index:2}] " if args[-1] == "numbered" else ""
            direction = "IN" if rule.chain == Chain.INPUT else "OUT"
            lines.append(f"{number}{target}  {action} {direction}  {source}")
        return CommandResult("\n".join(lines) + "\n")
    if args[:1] in (("allow",), ("deny",)):
        try:
            added = firewall.add(_rule(args[0], args[1:]))
        except ValueError as error:
            return CommandResult(stderr=f"ufw: {error}\n", exit_code=2)
        return CommandResult("Rule added\n" if added else "Skipping existing rule\n")
    return CommandResult(stderr="ufw: expected enable, allow, deny, or status [numbered]\n", exit_code=2)
