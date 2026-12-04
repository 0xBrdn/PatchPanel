from patchpanel.ad.auth import AuthenticationService, AuthMethod
from patchpanel.ad.domain import Domain


def test_ntlm_challenge_is_single_use_and_bound_to_its_issuer() -> None:
    domain = Domain("lab")
    user = domain.add_user("alice", "fixture")
    service = AuthenticationService(domain)
    nonce = service.begin_ntlm("Alice")
    assert AuthenticationService(domain).finish_ntlm(nonce, "fixture") is None
    ticket = service.finish_ntlm(nonce, "fixture")
    assert ticket is not None and ticket.method == AuthMethod.NTLM
    assert service.validate(ticket.token) is user
    assert service.finish_ntlm(nonce, "fixture") is None


def test_expired_and_incorrect_ntlm_challenges() -> None:
    now = 0.0
    domain = Domain("lab")
    user = domain.add_user("alice", "fixture")
    service = AuthenticationService(domain, lockout_threshold=1, clock=lambda: now)
    nonce = service.begin_ntlm("alice")
    now = 60.0
    assert service.finish_ntlm(nonce, "fixture") is None
    assert not user.locked
    nonce = service.begin_ntlm("alice")
    assert service.finish_ntlm(nonce, "incorrect") is None
    assert user.locked
    assert service.finish_ntlm(nonce, "fixture") is None
