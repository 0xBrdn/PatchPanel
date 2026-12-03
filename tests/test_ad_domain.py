import pytest

from patchpanel.ad import Domain

pytestmark = pytest.mark.v1


def test_domain_accounts_keep_salted_hashes_and_independent_lockout_state() -> None:
    domain = Domain("lab.example")
    staff = domain.add_ou("Staff")
    alice = domain.add_user("Alice", "shared password", staff)
    bob = domain.add_user("Bob", "shared password")
    assert domain.users["alice"] is alice and alice.ou is staff
    assert alice.password_hash.digest != bob.password_hash.digest
    assert alice.password_hash.matches("shared password")
    assert not alice.password_hash.matches("wrong")
    assert "shared password" not in repr(alice)
    assert alice.failed_logins == 0 and not alice.locked
    alice.failed_logins = 3
    alice.locked = True
    assert bob.failed_logins == 0 and not bob.locked
    with pytest.raises(ValueError, match="already exists"):
        domain.add_group("ALICE")


def test_units_are_scoped_by_parent_and_domain() -> None:
    domain = Domain("lab.example")
    east = domain.add_ou("East")
    west = domain.add_ou("West")
    staff = domain.add_ou("Staff", east)
    domain.add_ou("Staff", west)
    assert len(domain.organizational_units) == 4
    admins = domain.add_group("Admins", staff)
    assert domain.groups["admins"] is admins and admins.ou is staff
    with pytest.raises(ValueError, match="already exists"):
        domain.add_ou("STAFF", east)
    foreign = Domain("other.example").add_ou("East")
    with pytest.raises(ValueError, match="does not belong"):
        domain.add_group("Guests", foreign)
    assert "guests" not in domain.groups
