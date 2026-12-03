import pytest

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.parser import InvalidInput
from patchpanel.cli.ios.session import IosSession
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.port_security import PortSecurity, ViolationMode
from patchpanel.network.switch import Switch
from patchpanel.packets.frame import EthernetFrame, L2Payload

pytestmark = pytest.mark.v1


@pytest.fixture
def switch() -> Switch:
    ports = [NetworkInterface("GigabitEthernet0/1", 1000, link_up=True), NetworkInterface("Gi2", 1000)]
    return Switch(PhysicalDevice("sw", "switch", "office", interfaces=ports))


def test_configure_and_inspect_port_security(switch: Switch) -> None:
    session = IosSession("Switch", IosMode.CONFIG, switch)
    session.execute("int Gi0/1")
    session.execute("sw port")
    session.execute("sw port max 2")
    session.execute("sw port mac st")
    session.execute("sw port vi re")
    port = "GigabitEthernet0/1"
    assert switch.port_security(port) == PortSecurity(True, 2, True, ViolationMode.RESTRICT)
    assert switch.port_security("Gi2") == PortSecurity()
    for suffix in ("01", "02", "03"):
        frame = EthernetFrame(f"02:00:00:00:00:{suffix}", "ff:ff:ff:ff:ff:ff", 0x88B5, L2Payload())
        switch.learn(frame, port, now=0)
    session.execute("end")
    output = session.execute("sh port int Gi0/1")
    assert output and "Port Status: Secure-up" in output and "Security Violation Count: 1" in output
    running = session.execute("show running-config")
    assert running and " switchport port-security maximum 2" in running
    assert " switchport port-security mac-address sticky" in running
    assert " switchport port-security violation restrict" in running


def test_invalid_commands_and_disabling_port_security(switch: Switch) -> None:
    session = IosSession("Switch", switch=switch)
    with pytest.raises(InvalidInput):
        session.execute("show port-security interface Gi2")
    session.execute("enable")
    session.execute("conf t")
    with pytest.raises(InvalidInput):
        session.execute("switchport port-security")
    session.execute("int Gi2")
    session.execute("switchport port-security")
    with pytest.raises(ValueError):
        session.execute("sw port max 0")
    assert switch.port_security("Gi2") == PortSecurity(enabled=True)
    session.execute("sw port mac sticky")
    session.execute("no sw port mac sticky")
    session.execute("no sw port")
    assert switch.port_security("Gi2") == PortSecurity()
