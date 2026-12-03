from dataclasses import replace

import pytest

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.session import IosSession
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.switch import Switch
from patchpanel.packets.frame import EthernetFrame, L2Payload

pytestmark = pytest.mark.v1


FRAME = EthernetFrame("02:00:00:00:00:01", "ff:ff:ff:ff:ff:ff", 0x88B5, L2Payload())


@pytest.fixture
def configured() -> tuple[IosSession, Switch]:
    ports = [NetworkInterface(name, 1000, link_up=True) for name in ("desk", "uplink")]
    switch = Switch(PhysicalDevice("sw", "switch", "office", interfaces=ports))
    for vlan in (10, 11, 12, 20):
        switch.add_vlan(vlan, str(vlan))
    switch.set_access_vlan("desk", 11)
    session = IosSession("Switch", IosMode.CONFIG, switch)
    session.execute("int uplink")
    return session, switch


def test_trunk_mode_applies_the_stored_allowed_list(configured: tuple[IosSession, Switch]) -> None:
    session, switch = configured
    session.execute("sw tr al vl 10-12,20")
    assert switch.access_vlan("uplink") == 1
    session.execute("sw mo tr")
    assert switch.forward_frames(FRAME, "desk", 0) == {"uplink": replace(FRAME, vlan_id=11)}
    session.execute("sw tr al vl 20")
    session.execute("sw mo tr")
    assert switch.forward(FRAME, "desk", 1) == ()


def test_all_and_none_track_current_vlans(configured: tuple[IosSession, Switch]) -> None:
    session, switch = configured
    session.execute("switchport mode trunk")
    session.execute("sw tr al vl none")
    assert switch.forward(FRAME, "desk", 0) == ()
    session.execute("sw tr al vl all")
    switch.add_vlan(30, "new")
    switch.set_access_vlan("desk", 30)
    assert switch.forward(FRAME, "desk", 1) == ("uplink",)


@pytest.mark.parametrize("invalid", ["10,", "12-10", "0", "4095", "10,99"])
def test_invalid_list_preserves_trunk_configuration(configured: tuple[IosSession, Switch], invalid: str) -> None:
    session, switch = configured
    switch.set_trunk("uplink", {11}, native_vlan=11)
    with pytest.raises(ValueError):
        session.execute(f"switchport trunk allowed vlan {invalid}")
    assert switch.forward_frames(FRAME, "desk", 0) == {"uplink": FRAME}
