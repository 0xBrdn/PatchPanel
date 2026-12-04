import pytest

from patchpanel.ad.auth import AuthenticationService, AuthMethod
from patchpanel.ad.domain import Domain, TicketEncryption
from patchpanel.ad.events import EventId


@pytest.mark.parametrize("encryption", list(TicketEncryption))
def test_service_tickets_are_bound_to_the_principal_and_tgt(encryption: TicketEncryption) -> None:
    now = 0.0
    domain = Domain("lab")
    user = domain.add_user("alice", "fixture")
    domain.add_user("web", "fixture")
    domain.register_service("HTTP/desk", "web", encryption)
    with pytest.raises(ValueError, match="already registered"):
        domain.register_service("http/DESK", "alice")
    kdc = AuthenticationService(domain, ticket_lifetime=60, clock=lambda: now)
    tgt = kdc.authenticate("alice", "fixture")
    assert tgt is not None
    now = 10.0
    ticket = kdc.issue_service_ticket(tgt.token, "http/desk")
    assert ticket is not None
    assert ticket.encryption == encryption
    event, = (event for event in domain.security_events if event.event_id == EventId.SERVICE_TICKET_ISSUED)
    assert event.event_id.value == 4769
    assert (event.domain, event.account, event.spn, event.ticket_encryption) == ("lab", "alice", "HTTP/desk", encryption.value)
    assert ticket.expires_at == tgt.expires_at
    assert kdc.validate(ticket.token) is None
    assert kdc.validate_service_ticket(ticket.token, "HTTP/other") is None
    assert kdc.validate_service_ticket(ticket.token, "HTTP/DESK") is user
    short = kdc.issue_service_ticket(tgt.token, "http/desk", lifetime=5)
    assert short is not None
    now = 15.0
    assert kdc.validate_service_ticket(short.token, short.spn) is None
    now = 60.0
    assert kdc.validate_service_ticket(ticket.token, ticket.spn) is None
    assert kdc.issue_service_ticket(tgt.token, ticket.spn) is None


def test_only_kerberos_sessions_can_request_registered_services() -> None:
    domain = Domain("lab")
    domain.add_user("web", "fixture")
    domain.register_service("HTTP/desk", "web")
    kdc = AuthenticationService(domain)
    ntlm = kdc.authenticate("web", "fixture", AuthMethod.NTLM)
    assert ntlm is not None
    assert kdc.issue_service_ticket(ntlm.token, "HTTP/desk") is None
    tgt = kdc.authenticate("web", "fixture")
    assert tgt is not None
    assert kdc.issue_service_ticket(tgt.token, "HTTP/unknown") is None
    assert not any(event.event_id == EventId.SERVICE_TICKET_ISSUED for event in domain.security_events)


def test_tgt_audit_records_the_account_preauthentication_policy() -> None:
    domain = Domain("lab")
    domain.add_user("alice", "fixture")
    domain.add_user("legacy", "fixture", preauth_required=False)
    kdc = AuthenticationService(domain)
    assert kdc.authenticate("legacy", "incorrect") is None
    assert kdc.authenticate("legacy", "fixture", AuthMethod.NTLM) is not None
    assert kdc.authenticate("alice", "fixture") is not None
    assert kdc.authenticate("legacy", "fixture") is not None

    events = [event for event in domain.security_events if event.event_id == 4768]
    assert [(event.account, event.preauth_required) for event in events] == [("alice", True), ("legacy", False)]
