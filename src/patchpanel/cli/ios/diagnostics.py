from collections.abc import Callable
from dataclasses import dataclass
from ipaddress import IPv4Address, IPv4Network

from patchpanel.cli.ios.show import _table
from patchpanel.network.host import HostNic
from patchpanel.packets.arp import ArpRequest
from patchpanel.packets.frame import EthernetFrame, L3Payload
from patchpanel.packets.icmp import IcmpEchoReply, IcmpEchoRequest


@dataclass
class Ipv4Diagnostics:
    host: HostNic | None = None
    prefix_length: int = 32
    exchange: Callable[[EthernetFrame], EthernetFrame | None] | None = None

    def __post_init__(self) -> None:
        if not 0 <= self.prefix_length <= 32:
            raise ValueError("IPv4 prefix length must be between 0 and 32")

    def _connected_network(self) -> IPv4Network | None:
        if self.host is None:
            return None
        nic = self.host.interface
        if self.host.address is None or not nic.admin_up or not nic.link_up:
            return None
        return IPv4Network((self.host.address, self.prefix_length), strict=False)

    def show_arp(self) -> str:
        rows = [("Protocol", "Address", "Hardware Addr", "Type", "Interface")]
        if self.host is None:
            return _table(rows)
        for ip, mac in sorted(self.host.arp_cache.items()):
            rows.append(("Internet", str(ip), mac, "ARPA", self.host.interface.id))
        return _table(rows)

    def show_routes(self) -> str:
        network = self._connected_network()
        if network is None or self.host is None:
            return "Gateway of last resort is not set"
        gateway = self.host.lease.gateway if self.host.lease else None
        lines = [f"Gateway of last resort is {gateway}" if gateway else "Gateway of last resort is not set"]
        lines.append(f"C    {network} is directly connected, {self.host.interface.id}")
        if gateway:
            lines.append(f"S*   0.0.0.0/0 via {gateway}")
        return "\n".join(lines)

    def ping(self, target: IPv4Address) -> str:
        results = "." * 5
        network = self._connected_network()
        source = self.host.address if self.host else None
        if network is not None and self.host is not None and source is not None:
            if target == source:
                results = "!" * 5
            elif self.exchange is not None:
                gateway = self.host.lease.gateway if self.host.lease else None
                next_hop = target if target in network else gateway
                if next_hop is not None:
                    results = self._probe(self.host, source, target, next_hop, self.exchange)
        count = results.count("!")
        return f"{results}\nSuccess rate is {count * 20} percent ({count}/5)"

    @staticmethod
    def _probe(
        host: HostNic, source: IPv4Address, target: IPv4Address, next_hop: IPv4Address,
        exchange: Callable[[EthernetFrame], EthernetFrame | None],
    ) -> str:
        if next_hop not in host.arp_cache:
            arp = ArpRequest(source, host.mac, next_hop)
            reply = exchange(EthernetFrame(host.mac, "ff:ff:ff:ff:ff:ff", 0x0806, arp))
            if reply is not None:
                host.receive(reply)
        mac = host.arp_cache.get(next_hop)
        if mac is None:
            return "." * 5
        results = []
        for sequence in range(1, 6):
            packet = L3Payload(source, target, 1, IcmpEchoRequest(1, sequence))
            reply = exchange(EthernetFrame(host.mac, mac, 0x0800, packet))
            expected = L3Payload(target, source, 1, IcmpEchoReply(1, sequence))
            success = (reply is not None and reply.destination_mac == host.mac
                       and reply.ethertype == 0x0800 and reply.payload == expected)
            results.append("!" if success else ".")
        return "".join(results)
