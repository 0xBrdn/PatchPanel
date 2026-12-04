from patchpanel.cli.linux.parser import CommandResult, LinuxShell
from patchpanel.cli.linux.state import ShellState


def test_lists_expand_at_execution_time_and_redirect_inside_the_simulated_host() -> None:
    shell = LinuxShell(ShellState("alice", "desk"))
    result = shell.execute("""export LABEL="two words"; echo "$LABEL" > 'a;b' && echo '$LABEL' >> 'a;b'; cat 'a;b'""")
    assert result == CommandResult("two words\n$LABEL\n")
    result = shell.execute("missing && echo skipped > skipped; echo $? | cat >> 'a;b'")
    assert result.exit_code == 0 and result.stderr
    assert shell.execute("cat 'a;b'").stdout == "two words\n$LABEL\n127\n"
    assert shell.execute("cat skipped").exit_code == 1
    assert shell.execute("echo overwrite > 'a;b'; cat 'a;b'").stdout == "overwrite\n"
    assert shell.execute("echo x >/missing/file && echo wrong").exit_code == 1
    assert shell.execute("echo x > 'a;b'; broken &&").exit_code == 2
    assert shell.execute("cat 'a;b'").stdout == "overwrite\n"


def test_scoped_identity_environment_and_history() -> None:
    shell = LinuxShell(ShellState("alice", "desk"))
    assert shell.execute("sudo whoami; whoami").stdout == "root\nalice\n"
    assert shell.execute("TEMP=value env | grep TEMP").stdout == "TEMP=value\n"
    assert shell.execute("echo ${TEMP}").stdout == "\n"
    assert shell.execute("history").stdout.endswith("    4  history\n")
    shell.state.sudo_allowed = False
    assert shell.execute("sudo whoami").exit_code == 1
