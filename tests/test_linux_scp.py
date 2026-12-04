from ipaddress import IPv4Address

from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.cli.linux.state import ShellState
from patchpanel.core.world import NetworkInterface
from patchpanel.network.host import HostNic
from patchpanel.packets.display import compile_filter


def test_authenticated_upload_and_download_are_visible_as_ssh() -> None:
    client = ShellState("alice", "desk")
    server = ShellState("bob", "files", password="Example")
    for number, host in enumerate((client, server), 1):
        nic = NetworkInterface("eth0", 1000, f"02:00:00:00:00:{number:02x}", link_up=True)
        host.attach_interface(HostNic(nic, IPv4Address(f"192.0.2.{number}")), 24)
    client.visible_peers.append(server)
    LinuxShell(server).execute("systemctl start sshd")
    shell = LinuxShell(client)
    content = "Confidential text\n" * 100
    client.output_file("report").content = content
    server.output_file("report").content = "original"
    assert "Trust" in shell.execute("scp report bob@files:").stdout
    assert "Password" in shell.execute("yes").stdout
    assert shell.execute("wrong").exit_code
    assert server.lookup("report").content == "original"
    assert not client.captures["eth0"].snapshot()
    for command in ("scp report bob@files:", "scp bob@files:report 'local copy'"):
        assert "Password" in shell.execute(command).stdout
        assert shell.execute("Example").exit_code == 0
        assert shell.state is client
    assert server.lookup("report").content == client.lookup("local copy").content == content
    for host in (client, server):
        records = host.captures["eth0"].snapshot()
        assert len(records) == 4
        assert all(compile_filter("ssh port 22")(entry) for entry in records)
        assert not any(compile_filter("contains Confidential")(entry) for entry in records)
        ports = [entry.frame.payload.payload.destination_port for entry in records]
        assert ports == [22, 22, 49152, 49152]
