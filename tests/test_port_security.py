import pytest

from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.port_security import PortSecurity, ViolationMode
from patchpanel.network.switch import Switch

pytestmark = pytest.mark.v1


def test_port_security_settings_are_independent_per_port() -> None:
    ports = [NetworkInterface(name, 1000) for name in ("Gi1", "Gi2")]
    switch = Switch(PhysicalDevice("switch", "switch", "office", interfaces=ports))
    config = PortSecurity(enabled=True, max_mac=3, sticky=True, violation_mode=ViolationMode.RESTRICT)
    switch.set_port_security("Gi1", config)

    assert switch.port_security("Gi1") == config
    assert switch.port_security("Gi2") == PortSecurity(False, 1, False, ViolationMode.SHUTDOWN)
    with pytest.raises(ValueError, match="Unknown switch port"):
        switch.set_port_security("Gi3", config)


@pytest.mark.parametrize("maximum", [0, -1, True, 1.5])
def test_invalid_mac_limit_is_rejected(maximum: int) -> None:
    with pytest.raises(ValueError, match="positive integer"):
        PortSecurity(max_mac=maximum)


def test_unknown_violation_mode_is_rejected() -> None:
    with pytest.raises(ValueError, match="ViolationMode"):
        PortSecurity(violation_mode="invalid")
