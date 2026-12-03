from dataclasses import replace

import pytest

from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.radius import RadiusServer
from patchpanel.network.switch import Dot1xState, Switch
from patchpanel.packets.eapol import EAPOL_ETHERTYPE, EapolStart
from patchpanel.packets.frame import EthernetFrame, L2Payload

pytestmark = pytest.mark.v1


MAC = "02:00:00:00:00:01"
DATA = EthernetFrame(MAC, "ff:ff:ff:ff:ff:ff", 0x0800, L2Payload())
OTHER = replace(DATA, source_mac="02:00:00:00:00:02")
SECRET = b"switch secret"


@pytest.fixture
def switch() -> Switch:
    ports = [NetworkInterface(name, 1000, link_up=True) for name in ("Gi1", "Gi2")]
    switch = Switch(PhysicalDevice("switch", "switch", "office", interfaces=ports))
    switch.set_dot1x_enabled("Gi1", True)
    switch.configure_mab("Gi1", RadiusServer(SECRET, mac_whitelist=[MAC]), SECRET, timeout=5)
    return switch


def test_fallback_waits_for_silence_then_checks_observed_mac(switch: Switch) -> None:
    assert switch.forward(DATA, "Gi1", 10) == ()
    assert switch.forward(DATA, "Gi1", 14) == ()
    assert switch.lookup(MAC, 14) is None
    switch.advance_mab(15)
    assert switch.dot1x_state("Gi1") is Dot1xState.AUTHORIZED
    assert switch.forward(DATA, "Gi1", 15) == ("Gi2",)
    assert switch.forward(OTHER, "Gi1", 16) == ()
    assert switch.lookup(MAC, 16) is None
    switch.advance_mab(21)
    assert switch.dot1x_state("Gi1") is Dot1xState.UNAUTHORIZED


def test_eapol_suppresses_fallback(switch: Switch) -> None:
    switch.forward(DATA, "Gi1", 0)
    switch.forward(replace(DATA, ethertype=EAPOL_ETHERTYPE, payload=EapolStart()), "Gi1", 4)
    switch.advance_mab(5)
    assert switch.forward(DATA, "Gi1", 10) == ()
    switch.advance_mab(15)
    assert switch.dot1x_state("Gi1") is Dot1xState.UNAUTHORIZED


def test_untrusted_radius_cannot_authorize(switch: Switch) -> None:
    switch.configure_mab("Gi1", RadiusServer(b"other", mac_whitelist=[MAC]), SECRET, timeout=1)
    switch.forward(DATA, "Gi1", 0)
    assert switch.forward(DATA, "Gi1", 1) == ()
    assert switch.dot1x_state("Gi1") is Dot1xState.UNAUTHORIZED


def test_disconnect_and_disable_cancel_fallback(switch: Switch) -> None:
    switch.forward(DATA, "Gi1", 0)
    port = switch.device.interfaces[0]
    port.link_up = False
    switch.advance_mab(5)
    port.link_up = True
    assert switch.forward(DATA, "Gi1", 6) == ()
    switch.disable_mab("Gi1")
    switch.advance_mab(11)
    assert switch.dot1x_state("Gi1") is Dot1xState.UNAUTHORIZED
