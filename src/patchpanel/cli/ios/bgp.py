from ipaddress import IPv4Address, IPv4Network

from patchpanel.network.bgp import Bgp
from patchpanel.network.router import Router


COMMANDS = (
    "neighbor <address> remote-as <asn>", "no neighbor <address>",
    "network <prefix>", "network <prefix> mask <mask>",
    "no network <prefix>", "no network <prefix> mask <mask>",
)


def configure(process: Bgp, tokens: tuple[str, ...]) -> None:
    remove = tokens[0] == "no"
    args = tokens[1:] if remove else tokens
    if args[0] == "neighbor":
        address = IPv4Address(args[1])
        if remove:
            process.neighbors.pop(address, None)
        else:
            process.add_neighbor(address, int(args[3]))
        return
    prefix = args[1]
    if len(args) == 4:
        prefix = f"{prefix}/{args[3]}"
    elif "/" not in prefix:
        first = IPv4Address(prefix).packed[0]
        length = 8 if first < 128 else 16 if first < 192 else 24
        prefix = f"{prefix}/{length}"
    network = IPv4Network(prefix)
    if remove:
        process.networks.discard(network)
    else:
        process.networks.add(network)


def show(router: Router, *, summary: bool) -> str:
    process = router.bgp
    if process is None:
        return "BGP is not configured"
    if summary:
        lines = [f"Local AS: {process.local_as}", "Neighbor  Remote AS  State  Prefixes received"]
        for address, peer in sorted(process.neighbors.items()):
            lines.append(f"{address}  {peer.remote_as}  {peer.state}  {len(peer.received)}")
        return "\n".join(lines)
    local = process.networks & router.bgp_origin_candidates()
    best = router.bgp_paths()
    lines = ["Status  Network  Next hop  AS path"]
    for prefix in sorted(local | best.keys()):
        if prefix in local:
            lines.append(f"*>  {prefix}  0.0.0.0  i")
        if prefix in best:
            path = best[prefix]
            status = "*" if prefix in local else "*>"
            lines.append(f"{status}  {prefix}  {path.next_hop}  {' '.join(map(str, path.as_path))}")
    return "\n".join(lines)
