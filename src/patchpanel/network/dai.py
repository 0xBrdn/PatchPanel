from collections import deque
from dataclasses import dataclass
from enum import StrEnum
from ipaddress import IPv4Address

from patchpanel.addresses import normalize_mac
from patchpanel.network.dhcp_snooping import DhcpSnooping
from patchpanel.packets.arp import ArpReply, ArpRequest
from patchpanel.packets.frame import EthernetFrame


class DaiDrop(StrEnum):
    MALFORMED = "Malformed ARP packet"
    SOURCE = "Sender MAC differs from Ethernet source"
    ACL = "Denied by ARP ACL"
    BINDING = "No matching DHCP binding"
    RATE = "ARP rate limit exceeded"


@dataclass(frozen=True)
class DaiViolation:
    time: float
    vlan_id: int
    port_id: str
    source_mac: str
    sender_ip: IPv4Address | None
    reason: DaiDrop


class DynamicArpInspection:
    def __init__(self, snooping: DhcpSnooping) -> None:
        self.vlans: set[int] = set()
        self.trusted_ports: set[str] = set()
        self.violations: list[DaiViolation] = []
        self._snooping = snooping
        self._acl: dict[tuple[int, IPv4Address, str], bool] = {}
        self._limits: dict[str, int] = {}
        self._arrivals: dict[str, deque[float]] = {}

    def set_acl_rule(self, vlan_id: int, address: IPv4Address, mac: str, *, permit: bool | None) -> None:
        key = vlan_id, address, normalize_mac(mac)
        if permit is None:
            self._acl.pop(key, None)
        else:
            self._acl[key] = permit

    def set_rate_limit(self, port_id: str, packets_per_second: int) -> None:
        if type(packets_per_second) is not int or packets_per_second < 1:
            raise ValueError("ARP rate limit must be a positive integer")
        self._limits[port_id] = packets_per_second
        self._arrivals.pop(port_id, None)

    def inspect(self, frame: EthernetFrame, port_id: str, vlan_id: int, now: float) -> DaiDrop | None:
        if frame.ethertype != 0x0806 or vlan_id not in self.vlans or port_id in self.trusted_ports:
            return None

        arrivals = self._arrivals.setdefault(port_id, deque())
        while arrivals and arrivals[0] <= now - 1:
            arrivals.popleft()
        arp = frame.payload
        address = arp.sender_ip if isinstance(arp, (ArpRequest, ArpReply)) else None
        if len(arrivals) >= self._limits.get(port_id, 15):
            reason = DaiDrop.RATE
            arrivals.clear()
        else:
            arrivals.append(now)
            if not isinstance(arp, (ArpRequest, ArpReply)):
                reason = DaiDrop.MALFORMED
            elif arp.sender_mac != frame.source_mac:
                reason = DaiDrop.SOURCE
            elif (permit := self._acl.get((vlan_id, arp.sender_ip, arp.sender_mac))) is not None:
                if permit:
                    return None
                reason = DaiDrop.ACL
            elif any(
                (entry.vlan_id, entry.port_id, entry.address, entry.mac) == (vlan_id, port_id, arp.sender_ip, arp.sender_mac)
                for entry in self._snooping.bindings(now)
            ):
                return None
            else:
                reason = DaiDrop.BINDING
        self.violations.append(DaiViolation(now, vlan_id, port_id, frame.source_mac, address, reason))
        return reason
