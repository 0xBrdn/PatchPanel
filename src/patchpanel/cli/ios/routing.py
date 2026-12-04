from collections import deque
from ipaddress import IPv4Address, IPv4Network

from patchpanel.cli.ios.parser import IncompleteCommand
from patchpanel.network.acl import AclAction, ExtendedRule, IPv4Acl, StandardRule
from patchpanel.network.router import Router


GLOBAL_COMMANDS = (
    "ip vrf <name>", "ip route <network> <mask> <gateway>",
    "ip route vrf <name> <network> <mask> <gateway>", "router ospf <process>",
    "no access-list <number>",
)
INTERFACE_COMMANDS = (
    "crypto map <name>", "no crypto map <name>",
    "ip nat inside", "ip nat outside", "no ip nat inside", "no ip nat outside",
    "ip address <address> <mask>", "no ip address", "ip vrf forwarding <name>",
    "ip access-group <number> in", "ip access-group <number> out",
    "no ip access-group <number> in", "no ip access-group <number> out",
)
_PROTOCOLS = {"ip": None, "icmp": 1, "tcp": 6, "udp": 17, "ospf": 89}


def acl_number(token: str) -> int:
    number = int(token)
    if not (1 <= number <= 199 or 1300 <= number <= 1999 or 2000 <= number <= 2699):
        raise ValueError("Invalid IPv4 access-list number")
    return number


def wildcard_network(address: str, wildcard: str) -> IPv4Network:
    bits = int(IPv4Address(wildcard))
    if bits & (bits + 1):
        raise ValueError("Wildcard mask must describe a contiguous IPv4 prefix")
    return IPv4Network((address, 32 - bits.bit_count()), strict=False)


def _network(words: deque[str]) -> IPv4Network:
    word = words.popleft()
    if word == "any":
        return IPv4Network("0.0.0.0/0")
    if word == "host":
        return IPv4Network((IPv4Address(words.popleft()), 32))
    if "/" in word or not words:
        return IPv4Network(word)
    return wildcard_network(word, words.popleft())


def _port(words: deque[str]) -> int | None:
    if words and words[0] == "eq":
        words.popleft()
        return int(words.popleft())
    return None


def append_rule(router: Router, tokens: tuple[str, ...]) -> None:
    number = acl_number(tokens[1])
    action = AclAction(tokens[2])
    words = deque(word.lower() for word in tokens[3:])
    try:
        if number <= 99 or 1300 <= number <= 1999:
            rule = StandardRule(action, _network(words))
        else:
            name = words.popleft()
            protocol = _PROTOCOLS[name] if name in _PROTOCOLS else int(name)
            source = _network(words)
            source_port = _port(words)
            destination = _network(words)
            rule = ExtendedRule(action, source, destination=destination, protocol=protocol,
                                source_port=source_port, destination_port=_port(words))
    except IndexError as error:
        raise IncompleteCommand() from error
    if words:
        raise ValueError("Unexpected access-list arguments")
    current = router.access_lists.get(number, IPv4Acl())
    router.access_lists[number] = IPv4Acl((*current.rules, rule))


def _address_text(network: IPv4Network) -> str:
    if network.prefixlen == 0:
        return "any"
    if network.prefixlen == 32:
        return f"host {network.network_address}"
    return f"{network.network_address} {network.hostmask}"


def rule_text(rule: StandardRule) -> str:
    source = _address_text(rule.source)
    if not isinstance(rule, ExtendedRule):
        return f"{rule.action} {source}"
    protocol = next((name for name, value in _PROTOCOLS.items() if value == rule.protocol), str(rule.protocol))
    destination = _address_text(rule.destination)
    if rule.source_port is not None:
        source += f" eq {rule.source_port}"
    if rule.destination_port is not None:
        destination += f" eq {rule.destination_port}"
    return f"{rule.action} {protocol} {source} {destination}"


def show_access_lists(router: Router) -> str:
    lines = []
    for number, acl in sorted(router.access_lists.items()):
        kind = "Standard" if number <= 99 or 1300 <= number <= 1999 else "Extended"
        lines.append(f"{kind} IP access list {number}")
        lines.extend(f" {index * 10} {rule_text(rule)}" for index, rule in enumerate(acl.rules, 1))
    return "\n".join(lines)


def global_config(router: Router) -> list[str]:
    lines = []
    for name in sorted(router.vrfs):
        lines.extend((f"ip vrf {name}", " exit"))
    for vrf in (None, *sorted(router.vrfs)):
        prefix = f"ip route vrf {vrf}" if vrf else "ip route"
        for network, gateway in sorted(router.static_routes_in(vrf).items()):
            lines.append(f"{prefix} {network.network_address} {network.netmask} {gateway}")
    for number, acl in sorted(router.access_lists.items()):
        lines.extend(f"access-list {number} {rule_text(rule)}" for rule in acl.rules)
    if router.bgp is not None:
        lines.append(f"router bgp {router.bgp.local_as}")
        for address, peer in sorted(router.bgp.neighbors.items()):
            lines.append(f" neighbor {address} remote-as {peer.remote_as}")
        for prefix in sorted(router.bgp.networks):
            lines.append(f" network {prefix.network_address} mask {prefix.netmask}")
        lines.append(" exit")
    if router.ospf_process is not None:
        lines.append(f"router ospf {router.ospf_process}")
        for network in sorted(router.ospf_networks):
            lines.append(f" network {network.network_address} {network.hostmask} area {int(router.ospf_area)}")
        lines.append(" exit")
    return lines


def interface_config(router: Router, port: str) -> list[str]:
    lines = []
    if name := router.vpn.interfaces.get(port):
        lines.append(f" crypto map {name}")
    if role := router.nat.interfaces.get(port):
        lines.append(f" ip nat {role}")
    if vrf := router.interface_vrf(port):
        lines.append(f" ip vrf forwarding {vrf}")
    if address := router.addresses.get(port):
        lines.append(f" ip address {address.ip} {address.netmask}")
    for direction in ("in", "out"):
        if number := router.access_groups.get((port, direction)):
            lines.append(f" ip access-group {number} {direction}")
    return lines


def configure_interface(router: Router, port: str, tokens: tuple[str, ...]) -> None:
    remove = tokens[0] == "no"
    args = tokens[1:] if remove else tokens
    if args[1] == "nat":
        if not remove:
            router.nat.interfaces[port] = args[2]
        elif router.nat.interfaces.get(port) == args[2]:
            del router.nat.interfaces[port]
    elif args[1] == "address":
        router.set_address(port, None if remove else f"{args[2]}/{args[3]}")
    elif args[1] == "vrf":
        if args[3] not in router.vrfs:
            raise ValueError(f"Unknown VRF: {args[3]}")
        router.set_interface_vrf(port, args[3])
    else:
        number = acl_number(args[2])
        direction = args[3]
        if not remove or router.access_groups.get((port, direction)) == number:
            router.bind_acl(port, direction, None if remove else number)


def show_routes(router: Router, vrf: str | None) -> str:
    connected = router.connected_routes_in(vrf)
    static = router.static_routes_in(vrf)
    learned = router.ospf_routes_in(vrf)
    lines = []
    gateway = None
    for network in sorted(connected.keys() | static.keys() | learned.keys()):
        if network in connected:
            lines.append(f"C    {network} is directly connected, {connected[network]}")
            continue
        hop = static.get(network)
        if hop is not None and any(hop in net and hop != router.addresses[port].ip for net, port in connected.items()):
            lines.append(f"S    {network} via {hop}")
            if network.prefixlen == 0:
                gateway = hop
        elif network in learned:
            lines.append(f"O    {network} via {learned[network].next_hop}")
    header = f"Gateway of last resort is {gateway}" if gateway else "Gateway of last resort is not set"
    return "\n".join([header, *lines])
