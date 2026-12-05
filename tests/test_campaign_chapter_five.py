from ipaddress import IPv4Address
from pathlib import Path

from patchpanel.cli.ios.session import IosSession
from patchpanel.core.mission_monitor import Outcome
from patchpanel.packets.frame import L3Payload, TcpSegment
from patchpanel.ui.menu import scenarios


def test_vendor_tunnel_preserves_https_after_containment() -> None:
    root = Path(__file__).resolve().parents[1] / "scenarios"
    chapter = next(s for s in scenarios(root) if s.path and s.path.name.startswith("05-supply-chain"))
    layout, mission = chapter.start("Blue")
    assert mission is not None and mission.outcome == Outcome.RUNNING
    vendor = layout.ios_devices["VENDOR"].routing
    core = layout.ios_devices["CORE"]
    assert vendor.vpn.establish("WAN", core.routing.vpn, "WAN")

    def deliver(port: int) -> L3Payload | None:
        packet = L3Payload(IPv4Address("10.5.1.10"), IPv4Address("10.5.2.20"), 6, TcpSegment(49152, port))
        outbound = vendor.forward(packet, "LAN")
        assert outbound is not None and outbound[1].protocol == 50
        inbound = core.routing.forward(outbound[1], "WAN")
        return inbound[1] if inbound else None

    ios = IosSession("CORE", switch=core, cabling=layout.world.cabling)
    for command in ("enable", "configure terminal",
                    "access-list 110 deny tcp host 198.51.100.10 host 10.5.2.20 eq 22",
                    "interface LAN", "ip access-group 110 out"):
        ios.execute(command)
    assert deliver(22) is None
    assert deliver(443) is None
    assert mission.advance(100) == Outcome.RUNNING
    ios.execute("exit")
    ios.execute("access-list 110 permit tcp host 198.51.100.10 host 10.5.2.20 eq 443")
    delivered = deliver(443)
    assert delivered is not None and delivered.source_ip == IPv4Address("198.51.100.10")
    assert mission.advance(100) == Outcome.WON
