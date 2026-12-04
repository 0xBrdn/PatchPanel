from hashlib import sha256
from ipaddress import IPv4Address

from patchpanel.network.vpn import VpnGateway

GLOBAL_COMMANDS = (
    "crypto isakmp policy <priority>", "crypto isakmp key <key> address <peer>",
    "crypto ipsec transform-set <name> esp-aes esp-sha-hmac",
    "crypto ipsec transform-set <name> esp-aes esp-sha256-hmac",
    "crypto map <name> <sequence> ipsec-isakmp", "ip local pool <name> <first> <last>",
)
POLICY_COMMANDS = ("encryption aes", "encryption aes 256", "hash sha", "hash sha256",
                   "authentication pre-share", "group <number>")
MAP_COMMANDS = ("set peer <address>", "set transform-set <name>", "match address <acl>")


def set_key(gateway: VpnGateway, peer: str, value: str) -> None:
    digest = bytes.fromhex(value[7:]) if value.startswith("sha256$") else sha256(value.encode()).digest()
    if len(digest) != 32:
        raise ValueError("Invalid simulated peer key digest")
    gateway.peer_keys[IPv4Address(peer)] = digest


def show_sessions(gateway: VpnGateway) -> str:
    lines = ["Peer  Type  Status  Transform  Client address"]
    for peer, tunnel in sorted(gateway.sessions.items()):
        if tunnel.active:
            kind = "remote-access" if tunnel.client_address else "site-to-site"
            lines.append(f"{peer}  {kind}  UP-ACTIVE  {' '.join(tunnel.transform)}  {tunnel.client_address or '-'}")
    return "\n".join(lines)


def config_lines(gateway: VpnGateway) -> list[str]:
    lines = []
    for peer, digest in sorted(gateway.peer_keys.items()):
        lines.append(f"crypto isakmp key sha256${digest.hex()} address {peer}")
    for priority, policy in sorted(gateway.policies.items()):
        lines.extend((f"crypto isakmp policy {priority}", f" encryption {policy.encryption}",
                      f" hash {policy.hash_algorithm}", " authentication pre-share", f" group {policy.group}", " exit"))
    for name, transforms in sorted(gateway.transforms.items()):
        lines.append(f"crypto ipsec transform-set {name} {' '.join(transforms)}")
    if gateway.client_pool:
        first, last = gateway.client_pool
        lines.append(f"ip local pool {gateway.pool_name} {first} {last}")
    for (name, sequence), entry in sorted(gateway.maps.items()):
        lines.append(f"crypto map {name} {sequence} ipsec-isakmp")
        if entry.peer:
            lines.append(f" set peer {entry.peer}")
        if entry.transform:
            lines.append(f" set transform-set {entry.transform}")
        if entry.acl is not None:
            lines.append(f" match address {entry.acl}")
        lines.append(" exit")
    return lines
