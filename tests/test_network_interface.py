import pytest

from patchpanel.core.world import NetworkInterface, PhysicalDevice

pytestmark = pytest.mark.v1


def test_new_interface_is_enabled_without_a_link() -> None:
    port = NetworkInterface("eth0", 1000)

    assert port.admin_up
    assert not port.link_up
    assert port.mac_address is None


@pytest.mark.parametrize("mac", ["02:AA:BB:CC:DD:EE", "02-AA-BB-CC-DD-EE"])
def test_interface_normalizes_mac_address(mac: str) -> None:
    assert NetworkInterface("eth0", 1000, mac).mac_address == "02:aa:bb:cc:dd:ee"


@pytest.mark.parametrize("mac", ["02:aa:bb:cc:dd", "02:aa:bb:cc:dd:gg"])
def test_interface_rejects_invalid_mac_address(mac: str) -> None:
    with pytest.raises(ValueError, match="MAC address"):
        NetworkInterface("eth0", 1000, mac)


@pytest.mark.parametrize("speed", [0, -1])
def test_interface_requires_positive_speed(speed: int) -> None:
    with pytest.raises(ValueError, match="speed"):
        NetworkInterface("eth0", speed)


def test_devices_have_independent_interfaces() -> None:
    server = PhysicalDevice("server", "server", "office")
    switch = PhysicalDevice("switch", "switch", "office")
    server.interfaces.append(NetworkInterface("eth0", 100))

    assert not switch.interfaces
