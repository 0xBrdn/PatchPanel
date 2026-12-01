from collections.abc import Mapping
from dataclasses import dataclass
from ipaddress import IPv4Address

from patchpanel.addresses import normalize_mac
from patchpanel.core.events import PortRef
from patchpanel.packets.arp import ArpReply, ArpRequest
from patchpanel.packets.capture import CapturedFrame


@dataclass(frozen=True)
class ArpConflict:
    interface: PortRef
    vlan_id: int | None
    address: IPv4Address
    expected_mac: str
    claimed_mac: str
    gratuitous: bool


class ArpMonitor:
    def __init__(self, bindings: Mapping[tuple[int | None, IPv4Address], str]) -> None:
        self._bindings = {key: normalize_mac(mac) for key, mac in bindings.items()}

    def observe(self, capture: CapturedFrame) -> ArpConflict | None:
        frame = capture.frame
        arp = frame.payload
        if frame.ethertype != 0x0806 or not isinstance(arp, (ArpRequest, ArpReply)):
            return None
        if arp.sender_ip.is_unspecified:
            return None
        expected = self._bindings.get((frame.vlan_id, arp.sender_ip))
        if expected is None or expected == arp.sender_mac:
            return None
        return ArpConflict(
            capture.interface, frame.vlan_id, arp.sender_ip, expected, arp.sender_mac,
            gratuitous=arp.sender_ip == arp.target_ip,
        )
