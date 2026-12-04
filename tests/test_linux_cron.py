from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.cli.linux.state import ShellState
from patchpanel.core.clock import SimClock


def test_crontab_runs_on_simulated_minutes_and_isolated_user_tables() -> None:
    clock = SimClock(30)
    shell = LinuxShell(ShellState("alice", "desk", clock=clock))
    entry = "*/2 0 1 1 * echo tick >> ticks"
    shell.execute("crontab -e")
    shell.execute(entry)
    assert shell.execute(":wq").exit_code == 0
    assert shell.execute("sudo crontab -l").exit_code == 1
    assert shell.execute("crontab -l").stdout == entry + "\n"
    for _ in range(3):
        clock.advance()
    assert shell.execute("cat ticks").exit_code == 1
    clock.advance()
    assert shell.execute("cat ticks").stdout == "tick\n"
    shell.execute("crontab -e")
    shell.execute(":clear")
    shell.execute("99 * * * * echo invalid")
    assert shell.execute(":wq").exit_code == 1
    shell.execute(":q!")
    assert shell.execute("crontab -l").stdout == entry + "\n"
    shell.execute("crontab -e")
    shell.execute(":clear")
    shell.execute(":wq")
    for _ in range(4):
        clock.advance()
    assert shell.execute("cat ticks").stdout == "tick\n"
