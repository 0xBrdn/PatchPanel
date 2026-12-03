from datetime import UTC

import pytest

from patchpanel.ad import AuthenticationService, AuthMethod, Domain

pytestmark = pytest.mark.v1


def test_logon_events_cover_success_and_each_failure_path() -> None:
    domain = Domain("lab.example")
    domain.add_user("Alice", "private-password")
    auth = AuthenticationService(domain, lockout_threshold=1)
    ticket = auth.authenticate("alice", "private-password", AuthMethod.NTLM)
    assert ticket is not None
    assert auth.authenticate("missing", "private-password") is None
    assert auth.authenticate("ALICE", "incorrect-secret") is None
    assert auth.authenticate("alice", "private-password") is None

    events = domain.security_events
    assert [event.event_id for event in events] == [4624, 4625, 4625, 4625]
    assert [event.account for event in events] == ["Alice", "missing", "Alice", "Alice"]
    assert [event.reason for event in events] == [None, "Unknown account", "Incorrect password", "Account locked"]
    assert events[0].method == "NTLM" and events[1].method == "Kerberos"
    assert all(event.domain == domain.name and event.timestamp.tzinfo == UTC for event in events)
    assert all(secret not in repr(events) for secret in ("private-password", "incorrect-secret", ticket.token))


def test_privileged_membership_logs_actual_additions_only() -> None:
    domain = Domain("lab.example")
    domain.add_user("Alice", "secret")
    domain.add_group("Staff")
    domain.add_group("Operators", privileged=True)
    domain.add_member("Staff", "Alice")
    domain.add_member("Operators", "Staff")
    domain.add_member("operators", "STAFF")
    with pytest.raises(ValueError):
        domain.add_member("Operators", "missing")
    domain.add_member("Operators", "alice")
    assert [(e.event_id, e.account, e.group) for e in domain.security_events] == [
        (4728, "Staff", "Operators"), (4728, "Alice", "Operators"),
    ]
