import pytest

from patchpanel.ad.auth import AuthenticationService, AuthMethod
from patchpanel.ad.domain import Domain, TicketEncryption
from patchpanel.ad.policy import WorkstationPolicy


@pytest.mark.parametrize("setting", [
    "enforce_aes", "require_preauth", "protected_users", "laps_enabled",
    "require_smb_signing", "disable_llmnr", "disable_nbt_ns",
])
def test_hardening_controls_inherit_and_accept_explicit_exceptions(setting: str) -> None:
    domain = Domain("lab")
    office = domain.add_ou("office")
    domain.set_workstation_policy(None, WorkstationPolicy(**{setting: True}))
    assert getattr(domain.workstation_policy(office), setting) is True
    domain.set_workstation_policy(office, WorkstationPolicy(**{setting: False}))
    assert getattr(domain.workstation_policy(office), setting) is False
    with pytest.raises(ValueError, match="boolean"):
        WorkstationPolicy(**{setting: 1})


def test_effective_policy_controls_authentication_and_ticket_issuance() -> None:
    domain = Domain("lab")
    office = domain.add_ou("office")
    domain.add_user("alice", "fixture", office, preauth_required=False)
    domain.add_user("web", "fixture")
    domain.register_service("HTTP/legacy", "web", TicketEncryption.RC4)
    domain.register_service("HTTP/current", "web")
    auth = AuthenticationService(domain)
    domain.set_workstation_policy(office, WorkstationPolicy(enforce_aes=True, require_preauth=True))
    tgt = auth.authenticate("alice", "fixture")
    assert tgt is not None
    assert domain.security_events[-1].preauth_required is True
    assert auth.issue_service_ticket(tgt.token, "HTTP/legacy") is None
    assert auth.issue_service_ticket(tgt.token, "HTTP/current") is not None
    domain.set_workstation_policy(office, WorkstationPolicy(protected_users=True))
    assert auth.authenticate("alice", "fixture", AuthMethod.NTLM) is None
    assert auth.issue_service_ticket(tgt.token, "HTTP/legacy") is None
    domain.set_workstation_policy(office, None)
    assert auth.issue_service_ticket(tgt.token, "HTTP/legacy") is not None
