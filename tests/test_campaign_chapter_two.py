from dataclasses import replace
from pathlib import Path

import pytest

pytest.importorskip("pygame")

from patchpanel.cli.ios.session import IosSession
from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.core.mission_monitor import Outcome
from patchpanel.packets.frame import EthernetFrame, L2Payload, L3Payload, TcpSegment
from patchpanel.ui.menu import scenarios

pytestmark = pytest.mark.v1


def test_chapter_two_enforces_perimeter_policy():
    root = Path(__file__).resolve().parents[1] / "scenarios"
    chapter = next(s for s in scenarios(root) if s.path and s.path.name.startswith("02-"))
    layout, mission = chapter.start("Blue")
    assert not any(mission.results.values())
    devices = layout.ios_devices
    for name in ("SW1", "SW2"):
        ios = IosSession(name, switch=devices[name], cabling=layout.world.cabling)
        for command in ("enable", "configure terminal", "vlan 10", "exit", "vlan 20", "exit",
                        "interface Gi0/2", "switchport mode trunk", "switchport trunk allowed vlan 10,20",
                        "exit", "interface Gi0/1", "switchport access vlan 20"):
            ios.execute(command)
        if name == "SW1":
            ios.execute("switchport port-security")

    web = layout.linux_hosts["web"].interfaces["eth0"][0]
    client = layout.linux_hosts["client"].interfaces["eth0"][0]
    frame = EthernetFrame(web.mac, "ff:ff:ff:ff:ff:ff", 0x88B5, L2Payload())
    tagged = devices["SW1"].forward_frames(frame, "Gi0/1", now=1)["Gi0/2"]
    assert tagged.vlan_id == 20
    assert devices["SW2"].forward_frames(tagged, "Gi0/2", now=1) == {"Gi0/1": frame}

    edge = devices["EDGE"]
    https = L3Payload(client.address, web.address, 6, TcpSegment(49152, 443))
    ssh = replace(https, payload=TcpSegment(49152, 22))
    assert edge.routing.forward(ssh, "WAN") is not None
    ios = IosSession("EDGE", switch=edge, cabling=layout.world.cabling)
    for command in ("enable", "configure terminal", "access-list 101 permit tcp any host 192.0.2.10 eq 443",
                    "access-list 101 deny tcp any host 192.0.2.10 eq 22", "interface WAN", "ip access-group 101 in"):
        ios.execute(command)
    assert edge.routing.forward(https, "WAN") is not None
    assert edge.routing.forward(ssh, "WAN") is None
    assert mission.advance(1000) == Outcome.RUNNING
    assert LinuxShell(layout.linux_hosts["web"]).execute("systemctl stop telnet").exit_code == 0
    assert mission.advance(1000) == Outcome.WON
    assert not any(chapter.start("Blue")[1].results.values())
