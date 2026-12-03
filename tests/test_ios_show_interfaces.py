import pytest

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.session import IosSession
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.switch import Switch

pytestmark = pytest.mark.v1


@pytest.mark.parametrize("mode", [IosMode.USER, IosMode.PRIV])
def test_show_interfaces_reads_current_port_state(mode: IosMode) -> None:
    ports = [
        NetworkInterface("Gi1", 1000, link_up=True),
        NetworkInterface("Gi2", 100),
        NetworkInterface("Gi3", 1000, admin_up=False),
    ]
    switch = Switch(PhysicalDevice("switch", "switch", "closet", interfaces=ports))
    switch.add_vlan(10, "office")
    switch.set_access_vlan("Gi1", 10)
    switch.set_trunk("Gi2", {1, 10})
    session = IosSession("Switch", mode, switch)
    brief = session.execute("sh ip int br")
    assert brief is not None
    assert [row.split() for row in brief.splitlines()] == [
        ["Interface", "IP-Address", "OK?", "Method", "Status", "Protocol"],
        ["Gi1", "unassigned", "YES", "unset", "up", "up"],
        ["Gi2", "unassigned", "YES", "unset", "down", "down"],
        ["Gi3", "unassigned", "YES", "unset", "administratively", "down", "down"],
    ]
    status = session.execute("sh int stat")
    assert status is not None
    assert [row.split() for row in status.splitlines()] == [
        ["Port", "Status", "Vlan", "Speed"],
        ["Gi1", "connected", "10", "1000"],
        ["Gi2", "notconnect", "trunk", "100"],
        ["Gi3", "disabled", "1", "1000"],
    ]
    ports[1].link_up = True
    updated = session.execute("show interfaces status")
    assert updated is not None and updated.splitlines()[2].split()[1] == "connected"
    assert session.mode is mode
