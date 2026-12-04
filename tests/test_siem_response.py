import pytest

from patchpanel.ad.domain import Domain
from patchpanel.core.actor import Badge
from patchpanel.core.security.badges import CredentialRegistry
from patchpanel.core.world import Door, NetworkInterface, PhysicalDevice
from patchpanel.network.router import Router
from patchpanel.siem.response import ResponseActions


def test_response_actions_restore_prior_states_and_keep_the_audit_trail() -> None:
    actions = ResponseActions(clock=lambda: 12.5)
    port = NetworkInterface("Gi1", 1000)
    device = PhysicalDevice("edge", "router", "lab", interfaces=[port])
    router = Router(device)
    router.bind_acl("Gi1", "in", 22)
    domain = Domain("lab")
    user = domain.add_user("Alice", "fixture")
    registry = CredentialRegistry()
    badge = Badge("staff", 1)
    registry.register(badge)
    registry.clone("staff", "copy")
    doors = [Door("east", "a", "b"), Door("west", "a", "c", locked=True)]

    actions.shut_port("ops", device, "Gi1")
    actions.apply_acl("ops", router, "Gi1", "in", 33)
    actions.disable_account("ops", domain, "alice")
    actions.revoke_badge("ops", registry, "copy")
    actions.lock_doors("ops", doors)
    assert not port.admin_up and router.bound_acl("Gi1", "in") == 33
    assert user.locked and registry.is_revoked(badge) and all(door.locked for door in doors)
    for sequence in range(5, 0, -1):
        assert actions.undo("reviewer").undoes == sequence
    assert port.admin_up and router.bound_acl("Gi1", "in") == 22
    assert not user.locked and not registry.is_revoked(badge)
    assert [door.locked for door in doors] == [False, True]
    with pytest.raises(ValueError):
        actions.undo("reviewer")
    with pytest.raises(ValueError):
        actions.shut_port("ops", device, "unknown")
    assert len(actions.audit) == 10
    assert actions.audit[0].actor == "ops" and actions.audit[-1].actor == "reviewer"
