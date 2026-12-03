import pytest

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.parser import IncompleteCommand, InvalidInput
from patchpanel.cli.ios.session import IosSession
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.switch import Switch

pytestmark = pytest.mark.v1


@pytest.fixture
def switch() -> Switch:
    port = NetworkInterface("Gi1", 1000)
    return Switch(PhysicalDevice("switch", "switch", "closet", interfaces=[port]))


def test_create_name_reselect_and_assign_vlan(switch: Switch) -> None:
    session = IosSession("Switch", IosMode.CONFIG, switch)
    session.execute("vl 20")
    assert session.prompt == "Switch(config-vlan)#"
    assert switch.vlans[20] == "VLAN0020"
    session.execute("na Office-LAN")
    session.execute("exit")
    assert session.selected_vlan is None
    session.execute("vlan 20")
    assert switch.vlans[20] == "Office-LAN"
    session.execute("exit")
    switch.set_trunk("Gi1", {1, 20})
    session.execute("int Gi1")
    session.execute("sw mo ac")
    assert switch.access_vlan("Gi1") == 1
    session.execute("sw ac vl 20")
    session.execute("switchport mode access")
    assert switch.access_vlan("Gi1") == 20
    session.execute("end")
    output = session.execute("show vlan brief")
    assert output and output.splitlines()[-1].split() == ["20", "Office-LAN", "active", "Gi1"]


def test_invalid_vlan_commands_preserve_configuration(switch: Switch) -> None:
    session = IosSession("Switch", IosMode.CONFIG, switch)
    for token in ("0", "4095", "office"):
        with pytest.raises(ValueError, match="VLAN ID"):
            session.execute(f"vlan {token}")
    with pytest.raises(IncompleteCommand):
        session.execute("vlan")
    with pytest.raises(InvalidInput):
        session.execute("name Office")
    assert session.mode is IosMode.CONFIG and switch.vlans == {1: "default"}
    session.execute("interface Gi1")
    with pytest.raises(ValueError, match="Unknown VLAN"):
        session.execute("switchport access vlan 20")
    assert switch.access_vlan("Gi1") == 1
