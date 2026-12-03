import pytest

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.parser import InvalidInput
from patchpanel.cli.ios.session import IosSession
from patchpanel.core.cabling import Cabling, EthernetCable, PortRef
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.switch import Switch

pytestmark = pytest.mark.v1


def test_shutdown_and_no_shutdown_update_the_live_link() -> None:
    uplink = NetworkInterface("GigabitEthernet0/1", 1000)
    spare = NetworkInterface("GigabitEthernet0/2", 1000)
    nic = NetworkInterface("eth0", 1000)
    device = PhysicalDevice("sw", "switch", "office", interfaces=[uplink, spare])
    host = PhysicalDevice("pc", "workstation", "office", interfaces=[nic])
    wiring = Cabling(devices=[device, host])
    cable = EthernetCable("desk")
    wiring.plug(cable, PortRef("sw", uplink.id))
    wiring.plug(cable, PortRef("pc", nic.id))
    session = IosSession("Switch", IosMode.CONFIG, Switch(device), wiring)

    session.execute("int Gi0/1")
    assert session.prompt == "Switch(config-if)#"
    session.execute("shut")
    assert not uplink.admin_up and not uplink.link_up and not nic.link_up
    assert spare.admin_up
    session.execute("no shut")
    assert uplink.admin_up and uplink.link_up and nic.link_up
    session.execute("interface GigabitEthernet0/2")
    session.execute("shutdown")
    assert not spare.admin_up and uplink.link_up
    session.execute("end")
    assert session.selected_interface is None
    assert session.mode is IosMode.PRIV


def test_invalid_selection_preserves_context_and_exit_clears_it() -> None:
    port = NetworkInterface("Gi1", 1000)
    device = PhysicalDevice("sw", "switch", "office", interfaces=[port])
    session = IosSession("Switch", IosMode.CONFIG, Switch(device))
    with pytest.raises(InvalidInput):
        session.execute("shutdown")
    session.execute("interface gi1")
    with pytest.raises(InvalidInput):
        session.execute("interface gi2")
    assert session.selected_interface is port
    session.execute("shutdown")
    assert not port.admin_up
    session.execute("exit")
    assert session.mode is IosMode.CONFIG and session.selected_interface is None
    with pytest.raises(InvalidInput):
        session.execute("no shutdown")
