import pytest

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.parser import IncompleteCommand, InvalidInput
from patchpanel.cli.ios.session import IosSession

pytestmark = pytest.mark.v1


def test_navigate_between_exec_and_global_configuration() -> None:
    session = IosSession("Switch")
    assert session.prompt == "Switch>"
    for command, prompt in [
        ("en", "Switch#"),
        ("CONF t", "Switch(config)#"),
        ("exit", "Switch#"),
        ("conf t", "Switch(config)#"),
        ("end", "Switch#"),
        ("dis", "Switch>"),
    ]:
        session.execute(command)
        assert session.prompt == prompt


@pytest.mark.parametrize("mode", [IosMode.CONFIG_IF, IosMode.CONFIG_VLAN, IosMode.CONFIG_ROUTER])
@pytest.mark.parametrize(("command", "target"), [("exit", IosMode.CONFIG), ("end", IosMode.PRIV)])
def test_leave_configuration_submode(mode: IosMode, command: str, target: IosMode) -> None:
    session = IosSession("Router", mode)
    session.execute(command)
    assert session.mode is target


@pytest.mark.parametrize("mode", [IosMode.USER, IosMode.PRIV])
def test_exit_from_exec_closes_the_session(mode: IosMode) -> None:
    session = IosSession("Router", mode)
    session.execute("exit")
    assert session.mode is None
    assert session.prompt == ""
    with pytest.raises(RuntimeError, match="closed"):
        session.execute("enable")


def test_invalid_and_incomplete_commands_preserve_the_mode() -> None:
    session = IosSession("Switch")
    with pytest.raises(InvalidInput):
        session.execute("configure terminal")
    assert session.mode is IosMode.USER
    session.execute("enable")
    with pytest.raises(IncompleteCommand):
        session.execute("configure")
    assert session.mode is IosMode.PRIV
