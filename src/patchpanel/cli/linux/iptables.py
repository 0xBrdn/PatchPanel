from ipaddress import IPv4Network

from patchpanel.cli.linux.parser import Command, CommandResult
from patchpanel.cli.linux.state import ShellState
from patchpanel.network.acl import AclAction, ExtendedRule
from patchpanel.network.iptables import Chain, FilterRule, Verdict


_PROTOCOLS = {"all": None, "icmp": 1, "tcp": 6, "udp": 17}


def _rule(args: tuple[str, ...]) -> FilterRule:
    if len(args) % 2:
        raise ValueError("Missing rule argument")
    options = dict(zip(args[::2], args[1::2], strict=True))
    if len(options) * 2 != len(args) or options.keys() - {
        "-p", "-s", "-d", "--sport", "--dport", "-m", "--state", "--ctstate", "-j"
    }:
        raise ValueError("Invalid rule option")
    if options.get("-m") not in (None, "state", "conntrack"):
        raise ValueError("Unsupported match module")
    states = frozenset(options.get("--state", options.get("--ctstate", "")).upper().split(",")) - {""}
    if states - {"NEW", "ESTABLISHED", "RELATED", "INVALID"}:
        raise ValueError("Unknown connection state")
    protocol = options.get("-p", "all")
    if protocol not in _PROTOCOLS or "-j" not in options:
        raise ValueError("Expected a supported protocol and target")
    match = ExtendedRule(action=AclAction.PERMIT, protocol=_PROTOCOLS[protocol],
                         source=IPv4Network(options.get("-s", "0.0.0.0/0"), strict=False),
                         destination=IPv4Network(options.get("-d", "0.0.0.0/0"), strict=False),
                         source_port=int(options["--sport"]) if "--sport" in options else None,
                         destination_port=int(options["--dport"]) if "--dport" in options else None)
    return FilterRule(match, Verdict(options["-j"]), states)


def iptables(state: ShellState, command: Command, stdin: str) -> CommandResult:
    if state.user != "root":
        return CommandResult(stderr="iptables: permission denied\n", exit_code=1)
    table = state.iptables
    try:
        action, *rest = command.args
        if action in ("-L", "-F") and len(rest) <= 1:
            lines = []
            for chain in ([Chain(rest[0])] if rest else Chain):
                if action == "-F":
                    table.rules[chain].clear()
                    continue
                lines.append(f"Chain {chain} (policy {table.policies[chain]})")
                for rule in table.rules[chain]:
                    match = rule.match
                    proto = next(name for name, value in _PROTOCOLS.items() if value == match.protocol)
                    fields = [rule.target, proto, str(match.source), str(match.destination)]
                    if match.source_port is not None:
                        fields.append(f"spt:{match.source_port}")
                    if match.destination_port is not None:
                        fields.append(f"dpt:{match.destination_port}")
                    if rule.states:
                        fields.append("state " + ",".join(sorted(rule.states)))
                    lines.append(" ".join(fields))
            return CommandResult("".join(line + "\n" for line in lines))
        chain = Chain(rest[0])
        if action == "-P" and len(rest) == 2 and rest[1] in ("ACCEPT", "DROP"):
            table.policies[chain] = Verdict(rest[1])
        elif action == "-A":
            table.rules[chain].append(_rule(tuple(rest[1:])))
        elif action == "-D" and len(rest) == 2 and rest[1].isdecimal():
            index = int(rest[1]) - 1
            if not 0 <= index < len(table.rules[chain]):
                raise ValueError("Invalid rule number")
            del table.rules[chain][index]
        elif action == "-D":
            table.rules[chain].remove(_rule(tuple(rest[1:])))
        else:
            raise ValueError("Invalid operation")
    except (ValueError, IndexError) as error:
        return CommandResult(stderr=f"iptables: {error}\n", exit_code=2)
    return CommandResult()
