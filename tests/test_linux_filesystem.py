import pytest

from patchpanel.cli.linux.parser import CommandResult, LinuxShell
from patchpanel.cli.linux.state import File, ShellState

pytestmark = pytest.mark.v1


@pytest.fixture
def shell() -> LinuxShell:
    state = ShellState("alice", "workstation")
    state.lookup(".").entries.update({"notes": File("one\nTwo\n"), ".hidden": File("secret")})
    return LinuxShell(state)


def test_directory_and_listing(shell: LinuxShell) -> None:
    assert shell.execute("pwd").stdout == "/home/alice\n"
    assert shell.execute("ls").stdout == "notes\n"
    assert shell.execute("ls -a").stdout == ".\n..\n.hidden\nnotes\n"
    assert shell.execute("cd /etc").exit_code == 0
    assert shell.execute("cat hostname").stdout == "workstation\n"
    assert shell.execute("cd hostname").exit_code == 1
    assert shell.execute("pwd").stdout == "/etc\n"
    assert shell.execute("cd -").stdout == "/home/alice\n"
    assert shell.execute("cd /tmp | pwd").stdout == "/home/alice\n"


def test_files_and_pipeline_streams(shell: LinuxShell) -> None:
    assert shell.execute("cat notes | grep -in '^two$'") == CommandResult("2:Two\n")
    assert shell.execute("echo -n 'a b' | cat - notes") == CommandResult("a bone\nTwo\n")
    assert shell.execute("grep -v one notes") == CommandResult("Two\n")
    assert shell.execute("grep 'not found' notes") == CommandResult(exit_code=1)
    assert shell.execute("grep '[' notes").exit_code == 2
    mixed = shell.execute("cat missing notes")
    assert mixed.stdout == "one\nTwo\n" and mixed.exit_code == 1 and "missing" in mixed.stderr


def test_modes_are_shared_across_pipeline_stages(shell: LinuxShell) -> None:
    assert shell.execute("chmod 640 notes | cat").exit_code == 0
    assert shell.execute("chmod u+x notes").exit_code == 0
    assert shell.execute("ls -l notes").stdout == "-rwxr----- notes\n"
    assert shell.execute("chmod 999 notes").exit_code == 1
    assert shell.state.lookup("notes").mode == 0o740
