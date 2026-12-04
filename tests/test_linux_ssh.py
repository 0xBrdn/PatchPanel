from ipaddress import IPv4Address

from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.cli.linux.state import Directory, File, ShellState
from patchpanel.core.world import NetworkInterface
from patchpanel.network.host import HostNic


def host(name: str, index: int) -> ShellState:
    state = ShellState("alice", name, password="lab-secret")
    nic = NetworkInterface("eth0", 1000, f"02:00:00:00:00:{index:02x}", link_up=True)
    state.attach_interface(HostNic(nic, IPv4Address(f"192.0.2.{index}")), 24)
    return state


def test_password_host_trust_and_nested_exit() -> None:
    a, b, c = host("desk", 1), host("server", 2), host("store", 3)
    a.visible_peers.append(b)
    b.visible_peers.append(c)
    shell = LinuxShell(a)
    assert shell.execute("ssh alice@server").exit_code == 255
    for target in (b, c):
        LinuxShell(target).execute("systemctl start sshd")
        assert "Trust" in shell.execute(f"ssh {target.hostname}").stdout
        assert "Password" in shell.execute("yes").stdout
        assert shell.execute("lab-secret").exit_code == 0
        assert shell.state.hostname == target.hostname
    assert "lab-secret" not in shell.execute("history").stdout
    shell.execute("exit")
    assert shell.state.hostname == "server"
    shell.execute("exit")
    assert shell.state is a
    assert "Password" in shell.execute("ssh server").stdout
    assert shell.execute("wrong").exit_code == 255
    b.ssh_host_key = c.ssh_host_key
    assert "identification has changed" in shell.execute("ssh server").stderr


def test_authorized_simulated_key_and_firewall() -> None:
    client, server = host("desk", 1), host("server", 2)
    client.visible_peers.append(server)
    shell = LinuxShell(client)
    assert shell.execute("ssh-keygen -t ed25519").exit_code == 0
    key = shell.execute("cat ~/.ssh/id_ed25519.pub").stdout
    assert key.startswith("ssh-sim ")
    server.lookup(server.login_home).entries[".ssh"] = Directory({"authorized_keys": File(key)})
    remote = LinuxShell(server)
    remote.execute("systemctl start sshd")
    remote.execute("sudo ufw enable")
    assert shell.execute("ssh server").exit_code == 255
    remote.execute("sudo ufw allow ssh")
    assert "Trust" in shell.execute("ssh alice@192.0.2.2").stdout
    assert shell.execute("yes").exit_code == 0
    assert shell.state.hostname == "server"
