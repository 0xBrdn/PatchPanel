import pytest

from patchpanel.ad.auth import AuthenticationService
from patchpanel.ad.domain import Domain
from patchpanel.cli.linux.state import ShellState


def test_directory_session_cache_is_local_to_host_account_and_directory() -> None:
    now = 0.0
    domain = Domain("lab")
    domain.add_user("alice", "fixture")
    directory = AuthenticationService(domain, ticket_lifetime=10, clock=lambda: now)
    host = ShellState("alice", "desk")
    peer = ShellState("alice", "laptop")
    host.directory = peer.directory = directory
    ticket = directory.authenticate("alice", "fixture")
    assert ticket is not None
    host.directory_ticket = ticket
    assert peer.directory_ticket is None
    host.user = "bob"
    assert host.directory_ticket is None
    with pytest.raises(ValueError, match="current account"):
        host.directory_ticket = ticket
    host.directory_ticket = None
    host.user = "Alice"
    host.directory = AuthenticationService(domain)
    assert host.directory_ticket is None
    host.directory = directory
    assert host.directory_ticket is ticket
    now = 10.0
    assert host.directory_ticket is None
