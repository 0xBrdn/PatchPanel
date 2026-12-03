from dataclasses import replace
from ipaddress import IPv4Address

import pytest

from patchpanel.core.events import PortRef
from patchpanel.network.arp_monitor import ArpConflict, ArpMonitor
from patchpanel.packets.arp import ArpReply, ArpRequest
from patchpanel.packets.capture import CapturedFrame
from patchpanel.packets.frame import EthernetFrame

pytestmark = pytest.mark.v1


ADDRESS = IPv4Address("192.0.2.1")
EXPECTED = "02:aa:00:00:00:01"
OBSERVED = "02:00:00:00:00:02"
PORT = PortRef("switch", "Gi1")


@pytest.mark.parametrize("model", [ArpRequest, ArpReply])
@pytest.mark.parametrize("target", [ADDRESS, IPv4Address("192.0.2.2")])
def test_conflicting_claim_is_reported_without_replacing_the_binding(
    model: type[ArpRequest | ArpReply], target: IPv4Address
) -> None:
    monitor = ArpMonitor({(10, ADDRESS): EXPECTED.upper()})
    arp = model(ADDRESS, OBSERVED, target, "ff:ff:ff:ff:ff:ff")
    frame = EthernetFrame(OBSERVED, "ff:ff:ff:ff:ff:ff", 0x0806, arp, vlan_id=10)
    event = ArpConflict(PORT, 10, ADDRESS, EXPECTED, OBSERVED, gratuitous=target == ADDRESS)
    assert monitor.observe(CapturedFrame(PORT, frame)) == event
    legitimate = replace(frame, source_mac=EXPECTED, payload=replace(arp, sender_mac=EXPECTED))
    assert monitor.observe(CapturedFrame(PORT, legitimate)) is None
    assert monitor.observe(CapturedFrame(PORT, replace(frame, vlan_id=20))) is None


def test_address_probe_does_not_claim_the_probed_address() -> None:
    monitor = ArpMonitor({(None, ADDRESS): EXPECTED})
    probe = ArpRequest(IPv4Address(0), OBSERVED, ADDRESS)
    frame = EthernetFrame(OBSERVED, "ff:ff:ff:ff:ff:ff", 0x0806, probe)
    assert monitor.observe(CapturedFrame(PORT, frame)) is None
