from ipaddress import IPv4Address, IPv4Network

from patchpanel.cli.ios.routing import acl_number
from patchpanel.network.nat import AddressPool, Nat, SourceRule
from patchpanel.network.router import Router


GLOBAL_COMMANDS = (
    "ip nat pool <name> <first> <last> netmask <mask>",
    "ip nat pool <name> <first> <last> prefix-length <length>",
    "no ip nat pool <name>",
    *(prefix + "ip nat inside source static <local> <global>" for prefix in ("", "no ")),
    *(f"{prefix}ip nat inside source list <acl> {target} <name>{suffix}"
      for prefix in ("", "no ") for target in ("pool", "interface") for suffix in ("", " overload")),
)


def configure(router: Router, args: tuple[str, ...], remove: bool) -> None:
    nat = router.nat
    if args[2] == "pool":
        name = args[3]
        if remove:
            if any(rule.target == "pool" and rule.name == name for rule in nat.source_rules.values()):
                raise ValueError("NAT pool is in use")
            nat.named_pools.pop(name, None)
        else:
            first, last = map(IPv4Address, args[4:6])
            network = IPv4Network(f"{first}/{args[7]}", strict=False)
            pool = AddressPool(first, last, network)
            if name in nat.named_pools and nat.named_pools[name] != pool:
                raise ValueError("NAT pool already exists")
            nat.named_pools[name] = pool
        return
    if args[4] == "static":
        local, public = map(IPv4Address, args[5:])
        if remove:
            nat.remove_static(local, public)
        else:
            nat.add_static(local, public)
        return
    number, target, name = acl_number(args[5]), args[6], args[7]
    if target == "interface":
        names = [port.id for port in router.device.interfaces] + list(router.subinterfaces)
        name = next((port for port in names if port.lower() == name.lower()), "")
        if not name:
            raise ValueError("Unknown NAT interface")
    elif name not in nat.named_pools:
        raise ValueError(f"Unknown NAT pool: {name}")
    rule = SourceRule(number, target, name, args[-1] == "overload")
    if remove:
        nat.remove_rule(rule)
    elif number in nat.source_rules and nat.source_rules[number] != rule:
        raise ValueError("NAT source list already in use")
    else:
        nat.source_rules[number] = rule


def config_lines(nat: Nat) -> list[str]:
    lines = [f"ip nat pool {name} {pool.first} {pool.last} netmask {pool.network.netmask}"
             for name, pool in sorted(nat.named_pools.items())]
    lines.extend(f"ip nat inside source static {t.local} {t.public}" for t in nat.translations if t.kind == "static")
    for rule in nat.source_rules.values():
        suffix = " overload" if rule.overload else ""
        lines.append(f"ip nat inside source list {rule.acl} {rule.target} {rule.name}{suffix}")
    return lines


def show_translations(nat: Nat) -> str:
    lines = ["Pro  Inside global  Inside local  Type"]
    for entry in nat.translations:
        protocol = {1: "icmp", 6: "tcp", 17: "udp"}.get(entry.protocol, "---")
        public, local = str(entry.public), str(entry.local)
        if entry.public_port is not None:
            public += f":{entry.public_port}"
            local += f":{entry.local_port}"
        lines.append(f"{protocol}  {public}  {local}  {entry.kind}")
    return "\n".join(lines)
