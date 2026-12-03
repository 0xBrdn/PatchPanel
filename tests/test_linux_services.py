from ipaddress import IPv4Address

import pytest

from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.cli.linux.state import JournalEntry, ListeningSocket, Service, ShellState

pytestmark = pytest.mark.v1


def test_service_lifecycle_updates_status_journal_and_listeners() -> None:
    state = ShellState("root", "server")
    listener = ListeningSocket("tcp", IPv4Address("0.0.0.0"), 22, "sshd", 101)
    state.services["ssh.service"] = Service("Secure Shell", listeners=(listener,))
    shell = LinuxShell(state)
    assert shell.execute("systemctl status ssh").exit_code == 3
    assert shell.execute("systemctl start ssh").exit_code == 0
    assert shell.execute("systemctl start ssh.service").exit_code == 0
    assert "active (running)" in shell.execute("systemctl status ssh").stdout
    assert ":22 " in shell.execute("ss -tulnp").stdout
    assert shell.execute("systemctl restart ssh | cat").exit_code == 0
    assert shell.execute("systemctl stop ssh").exit_code == 0
    assert shell.execute("systemctl stop ssh").exit_code == 0
    assert ":22 " not in shell.execute("ss -tulnp").stdout
    assert [entry.message for entry in state.journal] == [
        "Started Secure Shell.", "Stopped Secure Shell.", "Started Secure Shell.", "Stopped Secure Shell.",
    ]


def test_journal_filters_before_tailing_and_reports_errors() -> None:
    state = ShellState("alice", "host")
    state.journal.extend([
        JournalEntry("ssh.service", "First"), JournalEntry("ssh.service", "Second"), JournalEntry("dns.service", "Third"),
    ])
    shell = LinuxShell(state)
    assert len(shell.execute("journalctl").stdout.splitlines()) == 3
    result = shell.execute("journalctl -n 1 -u ssh --no-pager | grep Second")
    assert result.exit_code == 0 and result.stdout.endswith("host ssh.service: Second\n")
    assert shell.execute("journalctl -n 0").stdout == ""
    assert shell.execute("journalctl -n invalid").exit_code != 0
    assert shell.execute("systemctl status unknown").exit_code == 4
    assert shell.execute("systemctl start unknown").exit_code != 0
    assert len(state.journal) == 3
