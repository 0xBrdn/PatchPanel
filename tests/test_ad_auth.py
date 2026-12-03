import pytest

from patchpanel.ad import AuthenticationService, AuthMethod, Domain

pytestmark = pytest.mark.v1


@pytest.mark.parametrize("method", list(AuthMethod))
def test_grant_resets_failure_count_and_expires_at_deadline(method: AuthMethod) -> None:
    now = 100
    domain = Domain("lab.example")
    user = domain.add_user("Alice", "correct")
    service = AuthenticationService(domain, ticket_lifetime=10, clock=lambda: now)
    assert service.authenticate("Alice", "wrong", method) is None
    assert user.failed_logins == 1
    ticket = service.authenticate("ALICE", "correct", method)
    assert ticket is not None
    assert (ticket.domain, ticket.username, ticket.method) == (domain.name, user.name, method)
    assert user.failed_logins == 0
    now = 109
    assert service.validate(ticket.token) is user
    assert service.validate("unknown") is None
    now = 110
    assert service.validate(ticket.token) is None


def test_lockout_is_per_account_and_shared_across_methods() -> None:
    domain = Domain("lab.example")
    alice = domain.add_user("Alice", "correct")
    bob = domain.add_user("Bob", "different")
    service = AuthenticationService(domain, lockout_threshold=2)
    ticket = service.authenticate("alice", "correct")
    assert ticket is not None
    assert service.authenticate("absent", "wrong") is None
    assert service.authenticate("alice", "wrong", AuthMethod.NTLM) is None
    assert not alice.locked
    assert service.authenticate("ALICE", "wrong", AuthMethod.KERBEROS) is None
    assert alice.locked and alice.failed_logins == 2
    assert service.authenticate("alice", "correct", AuthMethod.NTLM) is None
    assert service.validate(ticket.token) is None
    assert service.authenticate("bob", "different") is not None
    assert not bob.locked and bob.failed_logins == 0
