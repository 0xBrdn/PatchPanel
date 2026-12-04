import pytest

from patchpanel.ad import AuthenticationService, Domain
from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.cli.linux.state import ShellState
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.host import HostNic
from patchpanel.network.radius import RadiusServer, password_request
from patchpanel.network.switch import Dot1xState, Switch
from patchpanel.packets.radius import AccessReject

pytestmark = pytest.mark.v1


def test_directory_supplicant_uses_current_credentials_lockout_audit_and_vlan() -> None:
    domain = Domain("lab.example")
    alice = domain.add_user("Alice", "first")
    auth = AuthenticationService(domain, lockout_threshold=2)
    server = RadiusServer(b"secret", directory=auth, users={"Alice": "local"}, user_vlans={"ALICE": 20})
    port = NetworkInterface("Gi1", 1000, link_up=True)
    switch = Switch(PhysicalDevice("edge", "switch", "lab", interfaces=[port]), radius=(server, b"secret"))
    switch.add_vlan(20, "staff")
    switch.set_dot1x_enabled("Gi1", True)
    host = HostNic(NetworkInterface("eth0", 1000, "02:00:00:00:00:01", link_up=True))
    state = ShellState("alice", "host")
    state.attach_interface(host, 24, lambda frame: switch.forward_frames(frame, "Gi1", 0).get("Gi1"))
    shell = LinuxShell(state)
    for setting in ("identity aLiCe", "password first", "eap SIM-AD"):
        assert shell.execute("wpa_cli set_network 0 " + setting).exit_code == 0
    assert shell.execute("wpa_cli reassociate").exit_code == 0
    assert switch.access_vlan("Gi1") == 20
    domain.set_password("Alice", "second")
    assert shell.execute("wpa_cli reassociate").exit_code == 1
    assert switch.dot1x_state("Gi1") is Dot1xState.UNAUTHORIZED
    shell.execute("wpa_cli set_network 0 password second")
    assert shell.execute("wpa_cli reassociate").exit_code == 0
    assert alice.failed_logins == 0
    shell.execute("wpa_cli set_network 0 password local")
    assert shell.execute("wpa_cli reassociate").exit_code == 1
    assert shell.execute("wpa_cli reassociate").exit_code == 1
    assert alice.locked
    shell.execute("wpa_cli set_network 0 password second")
    assert shell.execute("wpa_cli reassociate").exit_code == 1
    created, *logons = domain.security_events
    assert created.event_id == 4720
    assert [event.event_id for event in logons] == [4624, 4625, 4624, 4625, 4625, 4625]
    assert all(event.method == "RADIUS" for event in logons)
    assert isinstance(server.authenticate(password_request(1, b"secret", "Alice", "local")), AccessReject)
