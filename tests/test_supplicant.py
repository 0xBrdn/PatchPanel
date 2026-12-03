import pytest

from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.host import HostNic, SupplicantConfig
from patchpanel.network.radius import RadiusServer
from patchpanel.network.switch import Dot1xState, Switch
from patchpanel.packets.eapol import EAPOL_ETHERTYPE, PAE_GROUP_MAC, EapFailure, EapRequestIdentity, EapSuccess
from patchpanel.packets.frame import EthernetFrame, L2Payload

pytestmark = pytest.mark.v1


MAC = "02:00:00:00:00:01"
DATA = EthernetFrame(MAC, "ff:ff:ff:ff:ff:ff", 0x0800, L2Payload())


@pytest.fixture
def switch() -> Switch:
    ports = [NetworkInterface(name, 1000, link_up=True) for name in ("client", "uplink")]
    secret = b"switch secret"
    server = RadiusServer(secret, users={"alice": "correct"}, mac_whitelist=[MAC])
    switch = Switch(PhysicalDevice("switch", "switch", "rack", interfaces=ports), radius=(server, secret))
    switch.set_dot1x_enabled("client", True)
    switch.set_mab_enabled("client", True)
    return switch


@pytest.mark.parametrize("valid", [True, False])
def test_supplicant_credentials_control_network_access(switch: Switch, valid: bool) -> None:
    config = SupplicantConfig("alice", "correct" if valid else "wrong")
    host = HostNic(NetworkInterface("eth0", 1000, MAC, link_up=True), supplicant=config)
    frame = host.start_dot1x()
    for now in range(3):
        assert frame is not None
        reply = switch.forward_frames(frame, "client", now)["client"]
        frame = host.receive(reply)
    assert frame is None
    assert isinstance(reply.payload, EapSuccess if valid else EapFailure)
    assert switch.forward(DATA, "client", 3) == (("uplink",) if valid else ())
    switch.advance_mab(60)
    assert switch.dot1x_state("client") == (Dot1xState.AUTHORIZED if valid else Dot1xState.UNAUTHORIZED)


def test_unconfigured_host_is_silent_and_uses_normal_mab_policy(switch: Switch) -> None:
    host = HostNic(NetworkInterface("eth0", 1000, MAC, link_up=True))
    identity = EthernetFrame("02:00:00:00:00:02", PAE_GROUP_MAC, EAPOL_ETHERTYPE, EapRequestIdentity(7))
    assert host.start_dot1x() is None
    assert host.receive(identity) is None
    assert switch.forward(DATA, "client", 0) == ()
    switch.advance_mab(30)
    assert switch.forward(DATA, "client", 31) == ("uplink",)
