import pytest

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.parser import InvalidInput
from patchpanel.cli.ios.session import IosSession
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.switch import Switch

pytestmark = pytest.mark.v1


def test_show_and_copy_use_current_device_configuration() -> None:
    ports = [NetworkInterface("Gi1", 1000), NetworkInterface("Gi2", 1000, admin_up=False)]
    switch = Switch(PhysicalDevice("sw", "switch", "office", interfaces=ports))
    switch.add_vlan(20, "staff")
    switch.set_access_vlan("Gi1", 20)
    switch.set_trunk("Gi2", {20, 1}, native_vlan=20)
    session = IosSession("Access-01", IosMode.PRIV, switch)
    expected = """hostname Access-01
!
vlan 1
 name default
!
vlan 20
 name staff
!
interface Gi1
 switchport access vlan 20
 switchport mode access
!
interface Gi2
 switchport trunk native vlan 20
 switchport trunk allowed vlan 1,20
 switchport mode trunk
 shutdown
end"""
    assert session.execute("sh run") == expected
    assert switch.startup_config is None
    assert session.execute("copy run start") == "[OK]"
    switch.add_vlan(20, "lab")
    other = IosSession("Access-01", IosMode.PRIV, switch)
    assert other.execute("sh run") == expected.replace("name staff", "name lab")
    assert switch.startup_config == expected
    other.execute("copy running-config startup-config")
    assert switch.startup_config == other.execute("show running-config")


@pytest.mark.parametrize("command", ["show running-config", "copy running-config startup-config"])
def test_configuration_files_require_privileged_exec(command: str) -> None:
    switch = Switch(PhysicalDevice("sw", "switch", "office"))
    session = IosSession("Switch", switch=switch)
    with pytest.raises(InvalidInput):
        session.execute(command)
    assert switch.startup_config is None
