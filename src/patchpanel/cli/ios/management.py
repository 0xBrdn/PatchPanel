from ipaddress import IPv4Address

from patchpanel.network.management import SEVERITIES, ManagementAgent


COMMANDS = (
    "logging host <address>", "no logging host <address>", "logging trap <level>", *(f"logging trap {level}" for level in SEVERITIES), "no logging trap",
    "snmp-server community <string>", "snmp-server community <string> ro", "snmp-server community <string> rw",
    "no snmp-server community <string>", "snmp-server host <address> <string>",
    "snmp-server host <address> version 2c <string>", "no snmp-server host <address>",
)


def configure(agent: ManagementAgent, args: tuple[str, ...], remove: bool) -> None:
    if args[:2] == ("logging", "host"):
        host = IPv4Address(args[2])
        if remove:
            agent.log_hosts.discard(host)
        else:
            agent.log_hosts.add(host)
    elif args[:2] == ("logging", "trap"):
        if remove:
            agent.log_level = 6
        else:
            level = args[2].lower()
            number = int(level) if level.isdecimal() else SEVERITIES.index(level)
            if not 0 <= number <= 7:
                raise ValueError("Syslog severity must be between 0 and 7")
            agent.log_level = number
    elif args[1] == "community":
        if remove:
            agent.communities.pop(args[2], None)
        else:
            agent.communities[args[2]] = args[3] if len(args) == 4 else "ro"
    elif remove:
        agent.trap_hosts.pop(IPv4Address(args[2]), None)
    else:
        agent.trap_hosts[IPv4Address(args[2])] = args[-1]


def config_lines(agent: ManagementAgent) -> list[str]:
    lines = [f"logging host {host}" for host in sorted(agent.log_hosts)]
    if agent.log_level != 6:
        lines.append(f"logging trap {SEVERITIES[agent.log_level]}")
    lines.extend(f"snmp-server community {name} {mode}" for name, mode in sorted(agent.communities.items()))
    lines.extend(f"snmp-server host {host} version 2c {name}" for host, name in sorted(agent.trap_hosts.items()))
    return lines


def show_logging(agent: ManagementAgent) -> str:
    hosts = ", ".join(map(str, sorted(agent.log_hosts))) or "none"
    lines = [f"Logging hosts: {hosts}", f"Trap level: {SEVERITIES[agent.log_level]}"]
    lines.extend(f"{SEVERITIES[msg.severity]}: {msg.message}" for msg in agent.logs)
    return "\n".join(lines)
