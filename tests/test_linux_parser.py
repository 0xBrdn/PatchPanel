import pytest

from patchpanel.cli.linux.parser import Command, CommandResult, LinuxShell, parse_pipeline
from patchpanel.cli.linux.state import ShellState

pytestmark = pytest.mark.v1


def test_parse_quotes_pipes_and_flags() -> None:
    first, second = parse_pipeline(r"""emit -an --label="two words" '|' a\|b ""|read -- -x""")
    assert first == Command("emit", ("-an", "--label=two words", "|", "a|b", ""))
    assert first.flags == ("-an", "--label=two words")
    assert second.args == ("--", "-x")
    assert second.flags == ()


@pytest.mark.parametrize("line", ["|a", "a|", "a||b", "a| |b", "a 'unfinished", "a " + chr(92)])
def test_invalid_pipeline_has_no_side_effects(line: str) -> None:
    def unexpected(*args):
        pytest.fail("A malformed pipeline must not run a command")

    shell = LinuxShell(ShellState("alice", "host"), {"a": unexpected})
    result = shell.execute(line)
    assert result.stderr and result.exit_code == shell.last_exit_code == 2


def test_pipeline_streams_and_exit_status() -> None:
    def emit(state, command, stdin):
        state.change_directory("/tmp")
        return CommandResult("hello", "warning\n", 1)

    def read(state, command, stdin):
        return CommandResult(stdin.upper(), state.cwd + "\n")

    shell = LinuxShell(ShellState("alice", "host"), {"emit": emit, "read": read})
    assert shell.execute("emit|read") == CommandResult("HELLO", "warning\n/home/alice\n")
    assert shell.last_exit_code == 0
    assert shell.execute("emit").exit_code == 1
    assert shell.state.cwd == "/tmp"
    assert shell.execute("missing") == CommandResult("", "missing: command not found\n", 127)
    assert shell.execute("  ").exit_code == shell.last_exit_code == 127
