from ipaddress import IPv4Address

import pytest

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.session import IosSession
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.switch import Switch
from patchpanel.packets.frame import L3Payload, UdpDatagram


@pytest.mark.parametrize(("target", "public"), [("pool OFFICE", "192.0.2.5"), ("interface wan overload", "192.0.2.1:2000")])
def test_ios_nat_translates_permitted_sources(target: str, public: str) -> None:
    switch = Switch(PhysicalDevice("r1", "router", "lab", interfaces=[
        NetworkInterface(name, 1000, link_up=True) for name in ("lan", "wan")
    ]))
    session = IosSession("r1", IosMode.CONFIG, switch)
    rule = f"ip nat inside source list 1 {target}"
    for command in ("interface lan", "ip address 10.0.0.1 255.255.255.0", "ip nat inside", "interface wan",
                    "ip address 192.0.2.1 255.255.255.0", "ip nat outside", "exit",
                    "access-list 1 deny host 10.0.0.3", "access-list 1 permit any",
                    "ip nat pool OFFICE 192.0.2.5 192.0.2.6 prefix-length 24",
                    "ip nat inside source static 10.0.0.4 192.0.2.8", rule, "end"):
        session.execute(command)
    for host, expected in (("10.0.0.2", public.split(":")[0]), ("10.0.0.3", "10.0.0.3"), ("10.0.0.4", "192.0.2.8")):
        packet = L3Payload(IPv4Address(host), IPv4Address("192.0.2.9"), 17, UdpDatagram(2000, 53))
        assert str(switch.routing.forward(packet, "lan")[1].source_ip) == expected
    assert public in session.execute("sh ip nat trans")
    assert rule in session.execute("show running-config")
    for command in ("conf t", "no " + rule, "no ip nat pool OFFICE", "no ip nat inside source static 10.0.0.4 192.0.2.8",
                    "interface lan", "no ip nat inside", "end"):
        session.execute(command)
    assert not switch.routing.nat.translations
    assert "lan" not in switch.routing.nat.interfaces
