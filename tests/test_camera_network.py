from ipaddress import IPv4Address

import pytest

from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.cli.linux.state import ShellState
from patchpanel.core.cabling import Cabling, EthernetCable, PortRef
from patchpanel.core.floors import FloorPosition
from patchpanel.core.security.camera import Camera
from patchpanel.core.security.camera_network import CameraNetwork
from patchpanel.core.world import NetworkInterface, PhysicalDevice
from patchpanel.network.switch import Switch


def test_camera_web_service_uses_live_wiring_vlan_and_service_state() -> None:
    device = PhysicalDevice("cam", "camera", "hall", interfaces=[
        NetworkInterface("eth0", 100, "02:00:00:00:00:01")])
    switch = Switch(PhysicalDevice("sw", "switch", "rack", interfaces=[
        NetworkInterface("Gi1", 1000), NetworkInterface("Gi2", 1000)]))
    poe = PortRef("sw", "Gi1")
    address = IPv4Address("192.0.2.10")
    endpoint = CameraNetwork(device, "eth0", address, vlan_id=20, poe_port=poe)
    camera = Camera("cam", FloorPosition("west", 0, 0, 0), 0, 90, 8, network=endpoint)
    assert camera.network is endpoint
    assert endpoint.nic.address == address
    listener, = endpoint.web_admin.listeners
    assert (listener.protocol, listener.address, listener.port) == ("tcp", address, 443)
    assert endpoint.default_credentials
    wiring = Cabling(devices=[device, switch.device])
    cable = EthernetCable("camera-cord")
    wiring.plug(cable, PortRef("cam", "eth0"))
    wiring.plug(cable, poe)
    assert not endpoint.web_admin_available(wiring, switch)
    switch.add_vlan(20, "Cameras")
    switch.set_access_vlan("Gi1", 20)
    assert endpoint.web_admin_available(wiring, switch)
    shell = LinuxShell(ShellState("operator", "desk"))
    endpoint.register_admin_page(shell.state, wiring, switch, username="operator", password="test")
    assert shell.execute("curl -k https://cam/admin").stdout == "Authentication required\n"
    assert shell.execute("curl -k -u operator:test https://192.0.2.10/admin").stdout == "Camera administration: cam\n"
    endpoint.web_admin.active = False
    assert shell.execute("curl -k -u operator:test https://cam/admin").exit_code
    assert not endpoint.web_admin_available(wiring, switch)
    endpoint.web_admin.active = True
    wiring.unplug(cable, poe)
    assert not endpoint.web_admin_available(wiring, switch)
    switch.set_access_vlan("Gi2", 20)
    wiring.plug(cable, PortRef("sw", "Gi2"))
    assert not endpoint.web_admin_available(wiring, switch)


@pytest.mark.parametrize(("vlan", "poe", "port"), [
    (0, PortRef("sw", "Gi1"), 443), (4095, PortRef("sw", "Gi1"), 443),
    (1, PortRef("sw"), 443), (1, PortRef("sw", "Gi1"), 65536),
])
def test_invalid_camera_network_configuration(vlan: int, poe: PortRef, port: int) -> None:
    device = PhysicalDevice("cam", "camera", "hall")
    with pytest.raises(ValueError, match="VLAN|uplink|admin port"):
        CameraNetwork(device, "eth0", IPv4Address("192.0.2.10"), vlan_id=vlan, poe_port=poe, admin_port=port)
