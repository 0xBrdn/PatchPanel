from pathlib import Path

from patchpanel.bridge.completion import shell_options, switch_options
from patchpanel.bridge.gameplay import Gameplay
from patchpanel.bridge.schema import TerminalComplete, TerminalInput
from patchpanel.bridge.terminal import TerminalChannel
from patchpanel.cli.ios.session import IosSession
from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.cli.linux.state import Directory, ShellState


def test_virtual_paths_do_not_access_local_files_or_modify_the_shell() -> None:
    shell = LinuxShell(ShellState("operator", "desk"))
    shell.state.output_file("report draft.txt")
    shell.state.output_file(".hidden")
    shell.state.lookup(".").entries["reports"] = Directory()
    assert shell_options("cat rep", shell) == [r"cat report\ draft.txt", "cat reports/"]
    assert shell_options(r"cat report\ d", shell) == [r"cat report\ draft.txt"]
    assert shell_options("cd rep", shell) == ["cd reports/"]
    assert shell_options("ls ~", shell) == ["ls ~/"]
    assert shell_options("ls .h", shell) == ["ls .hidden"]
    assert shell_options("cat /etc/hos", shell) == ["cat /etc/hostname"]
    assert shell_options("ls /root/", shell) == []
    assert shell_options("cat /etc/hostname/", shell) == []
    assert shell_options("ls /no/such/path", shell) == []
    assert shell.state.cwd == "/home/operator"


def test_argument_and_pipeline_completion() -> None:
    shell = LinuxShell(ShellState("operator", "desk"))
    assert shell_options("ip -br a", shell) == ["ip -br addr"]
    assert shell_options("cat /etc/hostname | hea", shell) == ["cat /etc/hostname | head"]
    assert shell_options("systemctl status ss", shell) == ["systemctl status sshd.service"]
    assert shell_options("echo $H", shell) == ["echo $HOME", "echo $HOSTNAME"]


def test_response_bound_and_closed_session() -> None:
    shell = LinuxShell(ShellState("operator", "desk"))
    for i in range(50):
        shell.state.output_file(f"record{i}.txt")
    channel = TerminalChannel()
    channel.register_linux("desk", shell)
    query = TerminalComplete("desk", "ls rec")
    _, fields = channel.assist(query)
    assert fields["prefix"] == query.prefix and len(fields["candidates"]) == 32
    assert not channel.assist(TerminalComplete("desk", "x" * 513))[1]["candidates"]
    channel.handle_input(TerminalInput("desk", "exit"))
    assert not channel.assist(query)[1]["candidates"]


def test_switch_completion_uses_current_mode_and_actual_ports() -> None:
    root = Path(__file__).resolve().parents[1]
    game = Gameplay(next((root / "scenarios/campaign").glob("01-*.yaml")))
    session = IosSession("SW1", switch=game.services.ios_devices["SW1"])
    assert switch_options("en", session) == ["enable "]
    assert "show vlan " in switch_options("show ", session)
    assert switch_options("int g", session) == []
    session.execute("enable")
    session.execute("configure terminal")
    assert switch_options("int g", session) == ["int Gi0/1 ", "int Gi0/2 "]
    assert switch_options("interface gi0/2", session) == ["interface Gi0/2 "]
