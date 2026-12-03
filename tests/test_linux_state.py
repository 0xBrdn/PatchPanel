import pytest

from patchpanel.cli.linux.state import Directory, File, ShellState

pytestmark = pytest.mark.v1


@pytest.mark.parametrize(("user", "home"), [("alice", "/home/alice"), ("root", "/root")])
def test_shell_starts_in_home(user: str, home: str) -> None:
    shell = ShellState(user, "workstation")
    assert shell.user == shell.env["USER"] == user
    assert shell.hostname == shell.env["HOSTNAME"] == "workstation"
    assert shell.cwd == shell.env["HOME"] == shell.env["PWD"] == home
    assert isinstance(shell.lookup("."), Directory)
    assert shell.lookup("/etc/hostname") == File("workstation\n")


def test_directory_changes_and_failed_traversal() -> None:
    shell = ShellState("alice", "workstation")
    shell.change_directory("../../../../var//log/.")
    assert shell.env["OLDPWD"] == "/home/alice"
    assert shell.cwd == shell.env["PWD"] == "/var/log"
    for path, error in [("/etc/hostname", NotADirectoryError), ("/etc/hostname/..", NotADirectoryError),
                        ("missing/..", FileNotFoundError)]:
        with pytest.raises(error):
            shell.change_directory(path)
        assert shell.cwd == shell.env["PWD"] == "/var/log"
        assert shell.env["OLDPWD"] == "/home/alice"


def test_shells_have_independent_files_and_environment() -> None:
    first = ShellState("alice", "one")
    second = ShellState("alice", "two")
    first.env["EDITOR"] = "vi"
    home = first.lookup(".")
    assert isinstance(home, Directory)
    home.entries["notes"] = File("private", mode=0o600)
    assert first.lookup("notes") == File("private", mode=0o600)
    assert "EDITOR" not in second.env
    with pytest.raises(FileNotFoundError):
        second.lookup("notes")
