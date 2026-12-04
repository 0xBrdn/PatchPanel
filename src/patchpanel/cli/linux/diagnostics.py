from ipaddress import AddressValueError, IPv4Address, IPv4Network
from secrets import randbelow

from patchpanel.cli.linux.parser import Command, CommandResult
from patchpanel.cli.linux.state import ShellState
from patchpanel.network.iptables import Chain, Verdict
from patchpanel.network.host import HostNic
from patchpanel.packets.arp import ArpRequest
from patchpanel.packets.dns import DnsQuery, DnsResponse
from patchpanel.packets.frame import EthernetFrame, L3Payload, UdpDatagram
from patchpanel.packets.icmp import IcmpEchoReply, IcmpEchoRequest, IcmpTimeExceeded


def _send(state: ShellState, target: IPv4Address, payload: IcmpEchoRequest | UdpDatagram, ttl: int) -> L3Payload | None:
    routes: list[tuple[int, HostNic, IPv4Address]] = []
    for host, prefix in state.interfaces.values():
        if host.address is None or not host.interface.admin_up or not host.interface.link_up:
            continue
        if target in IPv4Network((host.address, prefix), strict=False):
            routes.append((prefix, host, target))
        elif host.lease and host.lease.gateway:
            routes.append((-1, host, host.lease.gateway))
    if not routes:
        return None
    _, host, hop = max(routes, key=lambda route: route[0])
    exchange = state.exchanges.get(host.interface.id)
    if exchange is None:
        return None
    if hop not in host.arp_cache:
        arp = ArpRequest(host.address, host.mac, hop)
        response = exchange(EthernetFrame(host.mac, "ff:ff:ff:ff:ff:ff", 0x0806, arp))
        if response is not None:
            host.receive(response)
    if hop not in host.arp_cache:
        return None
    protocol = 17 if isinstance(payload, UdpDatagram) else 1
    packet = L3Payload(host.address, target, protocol, payload, ttl)
    frame = exchange(EthernetFrame(host.mac, host.arp_cache[hop], 0x0800, packet))
    if (frame is not None and frame.ethertype == 0x0800 and frame.destination_mac == host.mac
            and isinstance(frame.payload, L3Payload) and frame.payload.destination_ip == host.address):
        return frame.payload
    return None


def _query(state: ShellState, name: str, kind: str, server: str | None = None) -> tuple[IPv4Address, DnsResponse]:
    servers = state.dns_servers or tuple(
        ip for host, _ in state.interfaces.values() if host.lease for ip in host.lease.dns_servers
    )
    if server is not None:
        servers = (IPv4Address(server),)
    if not servers:
        raise ValueError("no DNS server configured")
    query = DnsQuery(randbelow(65536), name, kind)
    source_port = 49152 + randbelow(16384)
    for address in servers:
        packet = _send(state, address, UdpDatagram(source_port, 53, query), 64)
        if packet is None or packet.source_ip != address or packet.protocol != 17:
            continue
        udp = packet.payload
        if not isinstance(udp, UdpDatagram) or (udp.source_port, udp.destination_port) != (53, source_port):
            continue
        reply = udp.data
        if (isinstance(reply, DnsResponse) and reply.transaction_id == query.transaction_id
                and reply.name.rstrip(".").lower() == name.rstrip(".").lower() and reply.record_type.upper() == kind):
            return address, reply
    raise ValueError("no response from DNS server")


def _target(state: ShellState, name: str) -> IPv4Address:
    if name.lower() == "localhost":
        return IPv4Address("127.0.0.1")
    try:
        return IPv4Address(name)
    except AddressValueError:
        _, reply = _query(state, name, "A")
        for record in reply.answers:
            if reply.response_code == 0 and record.record_type.upper() == "A":
                return IPv4Address(record.value)
        raise ValueError(f"cannot resolve {name}") from None


def _probe(state: ShellState, target: IPv4Address, identifier: int, sequence: int, ttl: int) -> IPv4Address | None:
    request = IcmpEchoRequest(identifier, sequence)
    if target.is_loopback or any(host.address == target and host.interface.admin_up for host, _ in state.interfaces.values()):
        for payload in (request, IcmpEchoReply(identifier, sequence)):
            local = L3Payload(target, target, 1, payload, ttl)
            for chain in (Chain.OUTPUT, Chain.INPUT):
                if state.iptables.evaluate(chain, local) != Verdict.ACCEPT:
                    return None
        return target
    packet = _send(state, target, request, ttl)
    if packet is None or packet.protocol != 1:
        return None
    if packet.source_ip == target and packet.payload == IcmpEchoReply(identifier, sequence):
        return target
    if packet.payload == IcmpTimeExceeded(target, request):
        return packet.source_ip
    return None


def _arguments(args: tuple[str, ...], flag: str, default: int, maximum: int) -> tuple[str, int]:
    if len(args) == 1 and not args[0].startswith("-"):
        return args[0], default
    if len(args) == 3 and args[0] == flag and args[1].isascii() and args[1].isdecimal():
        count = int(args[1])
        if 1 <= count <= maximum:
            return args[2], count
    raise ValueError(f"expected [{flag} 1..{maximum}] destination")


def ping(state: ShellState, command: Command, stdin: str) -> CommandResult:
    try:
        name, count = _arguments(command.args, "-c", 4, 65535)
        target = _target(state, name)
    except ValueError as error:
        return CommandResult(stderr=f"ping: {error}\n", exit_code=2)
    identifier = randbelow(65536)
    lines = [f"PING {name} ({target})"]
    received = 0
    for sequence in range(1, count + 1):
        if _probe(state, target, identifier, sequence, 64) == target:
            received += 1
            lines.append(f"Reply from {target}: icmp_seq={sequence}")
    lines.append(f"{count} packets transmitted, {received} received, {(count - received) * 100 / count:g}% packet loss")
    return CommandResult("\n".join(lines) + "\n", exit_code=int(received == 0))


def traceroute(state: ShellState, command: Command, stdin: str) -> CommandResult:
    try:
        name, limit = _arguments(command.args, "-m", 30, 255)
        target = _target(state, name)
    except ValueError as error:
        return CommandResult(stderr=f"traceroute: {error}\n", exit_code=2)
    lines = [f"traceroute to {name} ({target}), {limit} hops max"]
    identifier = randbelow(65536)
    for ttl in range(1, limit + 1):
        hop = _probe(state, target, identifier, ttl, ttl)
        lines.append(f"{ttl:2}  {hop or '*'}")
        if hop == target:
            break
    return CommandResult("\n".join(lines) + "\n")


def dig(state: ShellState, command: Command, stdin: str) -> CommandResult:
    args = [arg for arg in command.args if arg != "+short" and not arg.startswith("@")]
    servers = [arg[1:] for arg in command.args if arg.startswith("@")]
    if len(args) not in (1, 2) or len(servers) > 1:
        return CommandResult(stderr="dig: expected [@server] name [type] [+short]\n", exit_code=1)
    try:
        _, reply = _query(state, args[0], args[1].upper() if len(args) == 2 else "A", next(iter(servers), None))
    except ValueError as error:
        return CommandResult(stderr=f"dig: {error}\n", exit_code=1)
    if "+short" in command.args:
        return CommandResult("".join(f"{r.value}\n" for r in reply.answers))
    status = {0: "NOERROR", 2: "SERVFAIL", 3: "NXDOMAIN", 5: "REFUSED"}.get(reply.response_code, str(reply.response_code))
    answers = "".join(f"{r.name} {r.ttl} IN {r.record_type} {r.value}\n" for r in reply.answers)
    return CommandResult(f";; status: {status}\n;; ANSWER SECTION:\n{answers}")


def nslookup(state: ShellState, command: Command, stdin: str) -> CommandResult:
    if len(command.args) not in (1, 2):
        return CommandResult(stderr="nslookup: expected name [server]\n", exit_code=1)
    name, *servers = command.args
    try:
        server, reply = _query(state, name, "A", servers[0] if servers else None)
    except ValueError as error:
        return CommandResult(stderr=f"nslookup: {error}\n", exit_code=1)
    if reply.response_code or not reply.answers:
        return CommandResult(stderr=f"nslookup: no answer for {name} (rcode {reply.response_code})\n", exit_code=1)
    answers = "".join(f"Name: {r.name}\nAddress: {r.value}\n" for r in reply.answers)
    return CommandResult(f"Server: {server}\n{answers}")
