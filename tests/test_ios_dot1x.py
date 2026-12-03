import pytest

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.parser import InvalidInput
from patchpanel.cli.ios.session import IosSession
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.radius import RadiusServer
from patchpanel.network.switch import Dot1xState, Switch
from patchpanel.packets.frame import EthernetFrame, L2Payload

pytestmark = pytest.mark.v1


def test_ios_dot1x_configuration_and_live_state() -> None:
    ports = [NetworkInterface(name, 1000, link_up=True) for name in ("Gi1", "Gi2")]
    data = EthernetFrame("02:00:00:00:00:01", "ff:ff:ff:ff:ff:ff", 0x0800, L2Payload())
    secret = b"switch secret"
    server = RadiusServer(secret, mac_whitelist=[data.source_mac])
    switch = Switch(PhysicalDevice("sw", "switch", "office", interfaces=ports), radius=(server, secret))
    ios = IosSession("Switch", switch=switch)
    with pytest.raises(InvalidInput):
        ios.execute("show dot1x all")
    ios.execute("enable")
    ios.execute("conf t")
    with pytest.raises(InvalidInput):
        ios.execute("mab")
    ios.execute("int Gi1")
    with pytest.raises(InvalidInput):
        ios.execute("dot1x system-auth-control")
    ios.execute("mab")
    ios.execute("auth port auto")
    assert switch.forward(data, "Gi1", 0) == ("Gi2",)
    ios.execute("exit")
    ios.execute("dot sys")
    assert switch.forward(data, "Gi1", 1) == ()
    switch.advance_mab(31)
    assert switch.forward(data, "Gi1", 31) == ("Gi2",)
    ios.execute("end")
    output = ios.execute("sh dot all")
    assert "System authentication control: enabled" in output
    assert output.splitlines()[2].split() == ["Gi1", "auto", "enabled", "authorized"]
    assert output.splitlines()[3].split() == ["Gi2", "force-authorized", "disabled", "inactive"]
    running = ios.execute("show running-config").splitlines()
    assert "dot1x system-auth-control" in running
    assert " authentication port-control auto" in running
    assert " mab" in running
    ios.execute("conf t")
    ios.execute("no dot sys")
    assert switch.dot1x_state("Gi1") is None
    ios.execute("dot sys")
    assert switch.dot1x_state("Gi1") is Dot1xState.UNAUTHORIZED
    ios.execute("int Gi1")
    ios.execute("no mab")
    ios.execute("no auth port auto")
    ios.execute("end")
    assert " mab" not in ios.execute("show running-config").splitlines()
    assert switch.forward(data, "Gi1", 32) == ("Gi2",)
