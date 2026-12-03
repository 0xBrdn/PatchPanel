import pytest

from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.cli.linux.state import ShellState
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.host import HostNic
from patchpanel.network.radius import RadiusServer
from patchpanel.network.switch import Dot1xState, Switch

pytestmark = pytest.mark.v1


def test_manage_wired_profile_and_authenticate_through_switch() -> None:
    secret = b"switch secret"
    server = RadiusServer(secret, users={"alice": "two words#1"})
    ports = [NetworkInterface("Gi1", 1000, link_up=True)]
    switch = Switch(PhysicalDevice("switch", "switch", "lab", interfaces=ports), radius=(server, secret))
    switch.set_dot1x_enabled("Gi1", True)
    host = HostNic(NetworkInterface("eth0", 1000, "02:00:00:00:00:01", link_up=True))
    state = ShellState("alice", "host")
    state.attach_interface(host, 24, lambda frame: switch.forward_frames(frame, "Gi1", 0).get("Gi1"))
    shell = LinuxShell(state)
    assert shell.execute("wpa_cli add_network").stdout == "0\n"
    for command in ("set_network 0 identity alice", "set_network 0 password 'two words#1'", "save_config", "reconfigure"):
        assert shell.execute("wpa_cli -i eth0 " + command).exit_code == 0
    assert switch.dot1x_state("Gi1") == Dot1xState.AUTHORIZED
    assert shell.execute("wpa_cli status").stdout == "wpa_state=COMPLETED\n"
    file = state.lookup("/etc/wpa_supplicant.conf")
    assert file.mode == 0o600
    file.content = file.content.replace("two words#1", "wrong")
    assert shell.execute("wpa_cli reconfigure").exit_code == 1
    assert switch.dot1x_state("Gi1") == Dot1xState.UNAUTHORIZED
    assert shell.execute("wpa_cli status").stdout == "wpa_state=DISCONNECTED\n"
    assert len(state.captures["eth0"].snapshot()) == 12


def test_invalid_profile_preserves_host_config_and_unknown_interface_fails() -> None:
    state = ShellState("alice", "host")
    host = HostNic(NetworkInterface("eth0", 1000, "02:00:00:00:00:01", link_up=True))
    state.attach_interface(host, 24)
    shell = LinuxShell(state)
    state.lookup("/etc/wpa_supplicant.conf").content = 'network={\nidentity="alice"\n}'
    assert shell.execute("wpa_cli reconfigure").exit_code == 1
    assert host.supplicant is None
    assert shell.execute("wpa_cli -i missing status").exit_code == 1
