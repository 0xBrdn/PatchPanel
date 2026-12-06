import pytest

from patchpanel.bridge.commands import CommandDispatcher
from patchpanel.bridge.schema import Command, Event as BridgeEvent, TerminalInput
from patchpanel.bridge.terminal import TerminalChannel
from patchpanel.bridge.validation import decode_server_message, encode_message
from patchpanel.cli.ios.session import IosSession
from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.cli.linux.state import ShellState
from patchpanel.core.actor import Actor
from patchpanel.core.topology import World
from patchpanel.core.world import PhysicalDevice, Room
from patchpanel.network.switch import Switch


def test_terminal_channel_streams_ios_and_linux_sessions() -> None:
    emitted: list[BridgeEvent] = []
    channel = TerminalChannel(on_output=emitted.append)

    sw = Switch(PhysicalDevice("sw1", "switch", "server_room"))
    ios = IosSession("sw1", switch=sw)
    linux = LinuxShell(ShellState("operator", "pc1"))

    channel.register_ios("sw1", ios)
    channel.register_linux("pc1", linux)

    open_ios = channel.open_session("sw1")
    assert open_ios.fields == {
        "device_id": "sw1",
        "output": "",
        "prompt": "sw1>",
        "closed": False,
    }

    ios_resp = channel.handle_input(TerminalInput("sw1", "enable"))
    assert ios_resp.fields["prompt"] == "sw1#"
    assert ios_resp.fields["closed"] is False
    assert decode_server_message(encode_message(ios_resp)) == ios_resp

    ios_exit = channel.handle_input(TerminalInput("sw1", "exit"))
    assert ios_exit.fields["closed"] is True

    linux_out = channel.handle_input(TerminalInput("pc1", "whoami"))
    assert linux_out.fields == {
        "device_id": "pc1",
        "output": "operator\n",
        "prompt": "operator@pc1:~$ ",
        "closed": False,
    }

    linux_exit = channel.handle_input(TerminalInput("pc1", "exit"))
    assert linux_exit.fields["closed"] is True
    assert linux_exit.fields["prompt"] == ""

    assert [e.seq for e in emitted] == [0, 1, 2, 3, 4]


def test_terminal_channel_integrates_with_command_dispatcher() -> None:
    world = World(
        rooms=[Room("office", "Office")],
        devices=[PhysicalDevice("pc1", "workstation", "office")],
        actors=[Actor("player", "office", (0, 0))],
    )
    emitted: list[BridgeEvent] = []
    channel = TerminalChannel(on_output=emitted.append)
    channel.register_linux("pc1", LinuxShell(ShellState("operator", "pc1")))

    dispatcher = CommandDispatcher(
        world,
        on_terminal_input=lambda action: bool(channel.handle_input(action)),
    )
    assert dispatcher.dispatch(Command(1, 0, TerminalInput("pc1", "pwd"))) is True
    assert emitted[0].fields["output"] == "/home/operator\n"

    with pytest.raises(ValueError, match="Unknown terminal device"):
        channel.handle_input(TerminalInput("missing", "whoami"))
    with pytest.raises(ValueError, match="Unknown terminal device"):
        channel.open_session("missing")
