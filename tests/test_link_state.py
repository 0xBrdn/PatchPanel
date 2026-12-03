import pytest

from patchpanel.core.cabling import Cabling, EthernetCable, PortRef
from patchpanel.core.world import NetworkInterface, PatchPanel, PhysicalDevice, WallJack

pytestmark = pytest.mark.v1


def test_link_state_tracks_the_complete_path_and_wall_jack() -> None:
    nic = NetworkInterface("eth0", 1000)
    switch_port = NetworkInterface("01", 1000)
    pc = PhysicalDevice("pc", "workstation", "office", interfaces=[nic])
    switch = PhysicalDevice("switch", "switch", "closet", interfaces=[switch_port])
    jack = WallJack("jack", "office")
    panel = PatchPanel("panel", "rack", {"01": jack.id})
    wiring = Cabling(devices=[pc, switch], wall_jacks=[jack], panels=[panel])
    desk, patch = EthernetCable("desk"), EthernetCable("patch")
    front = PortRef(panel.id, "01")
    wiring.plug(desk, PortRef(pc.id, nic.id))
    wiring.plug(desk, PortRef(jack.id))
    wiring.plug(patch, PortRef(switch.id, switch_port.id))
    assert (nic.link_up, switch_port.link_up) == (False, False)

    wiring.plug(patch, front)
    assert (nic.link_up, switch_port.link_up) == (True, True)
    wiring.set_wall_jack_admin_up(jack.id, False)
    assert (nic.link_up, switch_port.link_up) == (False, False)
    wiring.set_wall_jack_admin_up(jack.id, True)
    assert (nic.link_up, switch_port.link_up) == (True, True)
    wiring.unplug(patch, front)
    assert (nic.link_up, switch_port.link_up) == (False, False)


@pytest.mark.parametrize("admin_up", [False, True])
def test_direct_link_requires_both_interfaces_enabled(admin_up: bool) -> None:
    left = NetworkInterface("eth0", 1000)
    right = NetworkInterface("eth0", 1000, admin_up=admin_up)
    wiring = Cabling(devices=[
        PhysicalDevice("left", "server", "office", interfaces=[left]),
        PhysicalDevice("right", "server", "office", interfaces=[right]),
    ])
    cable = EthernetCable("direct")
    wiring.plug(cable, PortRef("left", "eth0"))
    wiring.plug(cable, PortRef("right", "eth0"))

    assert (left.link_up, right.link_up) == (admin_up, admin_up)
