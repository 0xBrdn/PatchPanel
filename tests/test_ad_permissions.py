import pytest

from patchpanel.ad import AccessEntry, Domain, Permission, ResourcePermissions

pytestmark = pytest.mark.v1


def test_nested_memberships_handle_cycles_and_live_changes() -> None:
    domain = Domain("lab.example")
    domain.add_user("Alice", "password")
    team = domain.add_group("Team")
    domain.add_group("Staff")
    domain.add_group("Readers")
    domain.add_member("team", "ALICE")
    domain.add_member("staff", "Team")
    domain.add_member("readers", "staff")
    domain.add_member("staff", "readers")
    assert domain.groups_for("Alice") == {"team", "staff", "readers"}
    assert domain.groups_for("Staff") == {"readers"}
    with pytest.raises(ValueError, match="Unknown directory account"):
        domain.add_member("Team", "missing")
    team.members.clear()
    assert not domain.groups_for("Alice")


def test_permissions_are_scoped_to_the_resource_user_and_right() -> None:
    domain = Domain("lab.example")
    alice = domain.add_user("Alice", "password")
    domain.add_group("Team")
    domain.add_group("Staff")
    domain.add_member("Team", "Alice")
    domain.add_member("Staff", "Team")
    acl = ResourcePermissions(domain)
    grant = AccessEntry("STAFF", Permission.READ, True)
    deny = AccessEntry("alice", Permission.READ, False)
    acl.set_acl("Files", (grant,), share="Manuals")
    assert acl.permits(alice, "FILES", Permission.READ, share="manuals")
    assert not acl.permits(alice, "files", Permission.WRITE, share="manuals")
    assert not acl.permits(alice, "other", Permission.READ, share="manuals")
    assert not acl.permits(alice, "files", Permission.READ)
    for entries in [(grant, deny), (deny, grant)]:
        acl.set_acl("files", entries, share="manuals")
        assert not acl.permits(alice, "files", Permission.READ, share="manuals")
    acl.set_acl("files", (AccessEntry("alice", Permission.ADMIN, True),))
    assert acl.permits(alice, "files", Permission.ADMIN)
    foreign = Domain("other.example").add_user("Alice", "password")
    assert not acl.permits(foreign, "files", Permission.ADMIN)
    alice.locked = True
    assert not acl.permits(alice, "files", Permission.ADMIN)
