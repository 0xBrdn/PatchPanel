import pytest

from patchpanel.ad import Domain, PasswordPolicy, WorkstationPolicy

pytestmark = pytest.mark.v1


def test_password_policy_applies_to_creation_and_replacement() -> None:
    domain = Domain("lab.example", password_policy=PasswordPolicy(min_length=8, min_categories=3))
    for weak in ("Ab1", "lowercase", "letters123"):
        with pytest.raises(ValueError, match="password policy"):
            domain.add_user("Alice", weak)
    assert not domain.users
    alice = domain.add_user("Alice", "Letters123")
    previous = alice.password_hash
    with pytest.raises(ValueError, match="password policy"):
        domain.set_password("alice", "weak")
    assert alice.password_hash is previous
    domain.set_password("ALICE", "Symbols!")
    assert alice.password_hash.matches("Symbols!")


def test_workstation_policies_inherit_per_setting_and_restrict_existing_privileges() -> None:
    domain = Domain("lab.example")
    office = domain.add_ou("Office")
    lab = domain.add_ou("Lab", office)
    alice = domain.add_user("Alice", "password")
    domain.add_group("Helpdesk")
    domain.add_group("Operators")
    domain.add_member("Operators", "Helpdesk")
    domain.set_workstation_policy(None, WorkstationPolicy(usb_enabled=False, local_admin_groups={"OPERATORS"}))
    domain.set_workstation_policy(office, WorkstationPolicy(blocked_ports={"Eth1"}))
    domain.set_workstation_policy(lab, WorkstationPolicy(usb_enabled=True))
    assert not domain.workstation_policy(office).permits_port("usb0", usb=True)
    assert domain.workstation_policy(lab).permits_port("usb0", usb=True)
    assert not domain.workstation_policy(lab).permits_port("eth1")
    assert not domain.permits_local_admin(alice, lab, local_admin=True)
    domain.add_member("Helpdesk", "Alice")
    assert domain.permits_local_admin(alice, lab, local_admin=True)
    assert not domain.permits_local_admin(alice, lab, local_admin=False)
    domain.set_workstation_policy(lab, WorkstationPolicy(local_admin_groups=frozenset(), blocked_ports=frozenset()))
    assert not domain.permits_local_admin(alice, lab, local_admin=True)
    assert domain.workstation_policy(lab).permits_port("eth1")
    domain.set_workstation_policy(lab, None)
    assert domain.workstation_policy(lab) == domain.workstation_policy(office)
