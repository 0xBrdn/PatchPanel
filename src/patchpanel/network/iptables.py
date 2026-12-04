from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum
from ipaddress import IPv4Address
from time import monotonic

from patchpanel.network.acl import ExtendedRule
from patchpanel.packets.frame import EthernetFrame, L3Payload, L4Payload, TcpFlag, TcpSegment
from patchpanel.packets.icmp import IcmpEchoReply, IcmpEchoRequest, IcmpTimeExceeded, IcmpUnreachable


class Chain(StrEnum):
    INPUT = "INPUT"
    OUTPUT = "OUTPUT"
    FORWARD = "FORWARD"


class Verdict(StrEnum):
    ACCEPT = "ACCEPT"
    DROP = "DROP"
    REJECT = "REJECT"


@dataclass(frozen=True)
class FilterRule:
    match: ExtendedRule
    target: Verdict
    states: frozenset[str] = frozenset()


type Endpoint = tuple[IPv4Address, int]
type Flow = tuple[int, Endpoint, Endpoint]


class IpTables:
    def __init__(self, clock: Callable[[], float] = monotonic) -> None:
        self.rules: dict[Chain, list[FilterRule]] = {chain: [] for chain in Chain}
        self.policies = dict.fromkeys(Chain, Verdict.ACCEPT)
        self._clock = clock
        self._flows: dict[Flow, tuple[float, bool]] = {}

    def evaluate(self, chain: Chain, packet: L3Payload) -> Verdict:
        data = packet.payload
        sport = dport = 0
        if isinstance(data, L4Payload):
            sport, dport = data.source_port, data.destination_port
        elif isinstance(data, (IcmpEchoRequest, IcmpEchoReply)):
            sport = dport = data.identifier
        src, dst = (packet.source_ip, sport), (packet.destination_ip, dport)
        flow, reverse = (packet.protocol, src, dst), (packet.protocol, dst, src)
        now = self._clock()
        for key in [key for key, (last, _) in self._flows.items() if now - last >= 300]:
            del self._flows[key]
        established = reverse in self._flows or self._flows.get(flow, (0, False))[1]
        state = "ESTABLISHED" if established else "NEW"
        if isinstance(data, IcmpTimeExceeded):
            ident = data.echo.identifier
            parent = (1, (packet.destination_ip, ident), (data.destination, ident))
            state = "RELATED" if parent in self._flows else "INVALID"
        elif isinstance(data, IcmpEchoReply) and not established:
            state = "INVALID"
        verdict = next((r.target for r in self.rules[chain] if (not r.states or state in r.states)
                        and r.match.matches(packet)), self.policies[chain])
        if verdict == Verdict.ACCEPT and state in ("NEW", "ESTABLISHED"):
            key = reverse if reverse in self._flows else flow
            if isinstance(data, TcpSegment) and data.flags & TcpFlag.RST:
                self._flows.pop(key, None)
            else:
                self._flows[key] = now, established
        return verdict

    def inspect(self, chain: Chain, frame: EthernetFrame) -> Verdict:
        if frame.ethertype == 0x0800 and isinstance(frame.payload, L3Payload):
            return self.evaluate(chain, frame.payload)
        return Verdict.ACCEPT


def rejection(frame: EthernetFrame, address: IPv4Address | None) -> EthernetFrame | None:
    ip = frame.payload
    if not isinstance(ip, L3Payload) or isinstance(ip.payload, (IcmpUnreachable, IcmpTimeExceeded)):
        return None
    reply = L3Payload(address or ip.destination_ip, ip.source_ip, 1, IcmpUnreachable(ip.destination_ip))
    return EthernetFrame(frame.destination_mac, frame.source_mac, 0x0800, reply)
