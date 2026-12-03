from dataclasses import replace

import pytest

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.session import IosSession
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.port_security import PortSecurity, ViolationMode
from patchpanel.network.switch import Switch
from patchpanel.packets.frame import EthernetFrame, L2Payload

pytestmark = pytest.mark.v1


FIRST = EthernetFrame("02:00:00:00:00:01", "ff:ff:ff:ff:ff:ff", 0x88B5, L2Payload())
SECOND = replace(FIRST, source_mac="02:00:00:00:00:02")


@pytest.fixture
def switch() -> Switch:
    ports = [NetworkInterface(name, 1000, link_up=True) for name in ("Gi1", "Gi2")]
    return Switch(PhysicalDevice("sw", "switch", "office", interfaces=ports), aging_seconds=10)


def test_restrict_drops_excess_sources_without_disabling_port(switch: Switch) -> None:
    switch.set_port_security("Gi1", PortSecurity(enabled=True, violation_mode=ViolationMode.RESTRICT))
    assert switch.forward(FIRST, "Gi1", 0) == ("Gi2",)
    assert switch.forward(SECOND, "Gi1", 1) == ()
    assert switch.lookup(SECOND.source_mac, 1) is None
    assert switch.violation_count("Gi1") == 1
    assert switch.forward(FIRST, "Gi1", 2) == ("Gi2",)
    assert switch.forward(SECOND, "Gi1", 12) == ("Gi2",)


def test_sticky_source_survives_aging_and_cannot_move(switch: Switch) -> None:
    config = PortSecurity(enabled=True, sticky=True, violation_mode=ViolationMode.RESTRICT)
    switch.set_port_security("Gi1", config)
    switch.set_port_security("Gi2", config)
    switch.learn(FIRST, "Gi1", 0)
    switch.learn(SECOND, "Gi1", 20)
    switch.learn(FIRST, "Gi2", 21)
    assert switch.lookup(FIRST.source_mac, 21) == "Gi1"
    assert switch.lookup(SECOND.source_mac, 21) is None
    assert switch.violation_count("Gi1") == switch.violation_count("Gi2") == 1


def test_shutdown_blocks_both_directions_until_admin_reset(switch: Switch) -> None:
    switch.set_port_security("Gi1", PortSecurity(enabled=True))
    switch.learn(FIRST, "Gi1", 0)
    assert switch.forward(SECOND, "Gi1", 1) == ()
    assert switch.is_err_disabled("Gi1")
    assert switch.lookup(FIRST.source_mac, 1) is None
    assert switch.forward(FIRST, "Gi1", 2) == ()
    assert switch.forward(SECOND, "Gi2", 2) == ()
    session = IosSession("Switch", IosMode.PRIV, switch)
    status = session.execute("show interfaces status")
    assert status and "err-disabled" in status
    session.execute("conf t")
    session.execute("int Gi1")
    session.execute("shutdown")
    session.execute("no shutdown")
    assert switch.forward(FIRST, "Gi1", 3) == ("Gi2",)
