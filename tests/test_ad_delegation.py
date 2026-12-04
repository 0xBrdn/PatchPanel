from patchpanel.ad.domain import Domain


def test_source_policy_limits_delegation_to_registered_services() -> None:
    domain = Domain("lab")
    web = domain.add_user("web", "fixture")
    domain.add_user("backend", "fixture")
    domain.register_service("HTTP/front", "web")
    domain.register_service("SQL/data", "backend")
    domain.register_service("CIFS/data", "backend")

    assert not domain.permits_delegation("HTTP/front", "SQL/data")
    web.delegation_targets = frozenset({"sql/DATA"})
    assert domain.permits_delegation("http/FRONT", "SQL/data")
    assert not domain.permits_delegation("HTTP/front", "CIFS/data")
    web.unconstrained_delegation = True
    assert domain.permits_delegation("HTTP/front", "CIFS/data")
    assert not domain.permits_delegation("HTTP/front", "CIFS/unknown")
    web.locked = True
    assert not domain.permits_delegation("HTTP/front", "CIFS/data")


def test_resource_based_delegation_trusts_the_source_account() -> None:
    domain = Domain("lab")
    web = domain.add_user("web", "fixture")
    backend = domain.add_user("backend", "fixture")
    domain.register_service("HTTP/front", "web")
    domain.register_service("SQL/data", "backend")
    backend.trusted_delegators = (web,)
    assert domain.permits_delegation("HTTP/front", "SQL/data")
    assert not domain.permits_delegation("SQL/data", "HTTP/front")
    backend.locked = True
    assert not domain.permits_delegation("HTTP/front", "SQL/data")
