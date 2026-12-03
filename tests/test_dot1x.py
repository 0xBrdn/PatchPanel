from dataclasses import replace

import pytest

from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.switch import Dot1xState, Switch
from patchpanel.packets.eapol import EAPOL_ETHERTYPE, EapolStart, EapSuccess
from patchpanel.packets.frame import EthernetFrame, L2Payload

pytestmark = pytest.mark.v1


DATA = EthernetFrame("02:00:00:00:00:01", "ff:ff:ff:ff:ff:ff", 0x0800, L2Payload())


@pytest.fixture
def switch() -> Switch:
    ports = [NetworkInterface(name, 1000, link_up=True) for name in ("Gi1", "Gi2", "Gi3")]
    return Switch(PhysicalDevice("switch", "switch", "office", interfaces=ports))


def test_authorization_controls_learning_and_forwarding(switch: Switch) -> None:
    switch.set_dot1x_enabled("Gi1", True)
    assert switch.dot1x_state("Gi1") is Dot1xState.UNAUTHORIZED
    switch.learn(DATA, "Gi1", 0)
    assert switch.forward(DATA, "Gi1", 0) == ()
    assert switch.lookup(DATA.source_mac, 0) is None
    assert switch.forward(DATA, "Gi2", 1) == ("Gi3",)

    switch.set_dot1x_state("Gi1", Dot1xState.AUTHORIZED)
    switch.set_dot1x_enabled("Gi1", True)
    assert switch.forward(DATA, "Gi1", 2) == ("Gi2", "Gi3")
    assert switch.lookup(DATA.source_mac, 2) == "Gi1"
    switch.set_dot1x_state("Gi1", Dot1xState.UNAUTHORIZED)
    assert switch.lookup(DATA.source_mac, 3) is None
    assert switch.forward(DATA, "Gi1", 3) == ()

    switch.set_dot1x_enabled("Gi1", False)
    assert switch.forward(DATA, "Gi1", 4) == ("Gi2", "Gi3")
    switch.set_dot1x_enabled("Gi1", True)
    assert switch.lookup(DATA.source_mac, 4) is None


@pytest.mark.parametrize("payload", [EapolStart(), EapSuccess(1)])
def test_eapol_reaches_local_authenticator_on_unauthorized_port(switch: Switch, payload) -> None:
    received = []
    switch.on_eapol = lambda port, frame: received.append((port, frame))
    switch.set_dot1x_enabled("Gi1", True)
    frame = replace(DATA, destination_mac="01:80:c2:00:00:03", ethertype=EAPOL_ETHERTYPE, payload=payload)
    assert switch.forward_frames(frame, "Gi1", 0) == {}
    assert received == [("Gi1", frame)]
    assert switch.dot1x_state("Gi1") is Dot1xState.UNAUTHORIZED
    assert switch.lookup(frame.source_mac, 0) is None
