import pytest

from patchpanel.ad.auth import AuthenticationService
from patchpanel.ad.domain import Domain
from patchpanel.ad.permissions import AccessEntry, Permission, ResourcePermissions
from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.cli.linux.state import ShellState

pytestmark = pytest.mark.v1


@pytest.fixture
def shell():
    domain = Domain("lab.example")
    domain.add_user("Alice", "fixture")
    domain.add_group("Staff")
    state = ShellState("alice", "desktop")
    state.directory = AuthenticationService(domain)
    state.directory_ticket = state.directory.authenticate("Alice", "fixture")
    return LinuxShell(state)


def test_directory_query(shell):
    result = shell.execute("ldapsearch -x -b dc=LAB,dc=example '(sAMAccountName=STAFF)'")
    assert result.exit_code == 0
    assert result.stdout == "objectClass: group\nsAMAccountName: Staff\n"
    assert shell.execute("ldapsearch '(objectClass=user)'").stdout == "objectClass: user\nsAMAccountName: Alice\n"
    assert shell.execute("ldapsearch -b dc=other").exit_code == 32
    assert shell.execute("ldapsearch '(unknown=*)'").exit_code == 2


def test_directory_session_must_match_current_user(shell):
    shell.state.user = "Bob"
    assert shell.execute("ldapsearch").exit_code == 1
    shell.state.user = "Alice"
    shell.state.directory.domain.users["alice"].locked = True
    assert shell.execute("kerberoast").exit_code == 1
    assert not shell.state.journal


def test_kerberos_incident_replay(shell):
    result = shell.execute("kerberoast")
    assert result.exit_code == 0
    assert result.stdout.startswith("Training replay:")
    assert shell.state.journal[-1].message == result.stdout.rstrip()


def test_simulated_login_checks_workstation_permissions(shell):
    peer = ShellState("operator", "ws2")
    assert shell.execute("lateral-login ws2").exit_code == 1
    shell.state.visible_peers.append(peer)
    peer.server_permissions = ResourcePermissions(Domain("other.example"))
    assert shell.execute("lateral-login ws2").exit_code == 1
    assert not peer.journal

    peer.server_permissions = ResourcePermissions(shell.state.directory.domain)
    assert shell.execute("lateral-login WS2").exit_code == 1
    assert "denied" in peer.journal[-1].message
    peer.server_permissions.set_acl("ws2", (AccessEntry("alice", Permission.EXECUTE, True),))
    assert shell.execute("lateral-login WS2").exit_code == 0
    assert "permitted" in peer.journal[-1].message
    assert peer.user == "operator"
    assert peer.directory_ticket is None
