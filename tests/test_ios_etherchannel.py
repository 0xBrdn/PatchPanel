import pytest

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.session import IosSession
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.switch import Switch


def test_channel_configuration_and_operational_summary() -> None:
    ports = [NetworkInterface(name, 1000, link_up=True) for name in ("Gi1", "Gi2", "Gi3")]
    switch = Switch(PhysicalDevice("sw", "switch", "closet", interfaces=ports))
    session = IosSession("sw", IosMode.CONFIG, switch)
    for command in ("int po 7", "shut", "int Gi1", "channel-group 7 mode on", "int Gi2",
                    "channel-group 8 mode active", "int Gi3", "channel-group 8 mode passive", "end"):
        session.execute(command)
    summary = session.execute("sh ether summary")
    assert ["7", "Po7(SD)", "-", "Gi1(D)"] in [row.split() for row in summary.splitlines()]
    assert ["8", "Po8(SD)", "LACP", "Gi2(I)", "Gi3(I)"] in [row.split() for row in summary.splitlines()]
    config = session.execute("show running-config")
    assert "interface port-channel 7\n shutdown" in config
    assert "interface Gi3\n channel-group 8 mode passive" in config
    for command in ("conf t", "int po 7", "no shut", "int Gi2"):
        session.execute(command)
    with pytest.raises(ValueError):
        session.execute("channel-group 8 mode on")
    session.execute("no channel-group 8")
    session.execute("end")
    summary = session.execute("show etherchannel summary")
    assert "Po7(SU)" in summary and "Gi1(P)" in summary
    assert "Gi2" not in summary and "Gi3(I)" in summary
