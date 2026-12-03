from ipaddress import IPv4Address

import pytest

from patchpanel.core.actor import Actor
from patchpanel.core.cabling import EthernetCable, PortRef
from patchpanel.core.events import CameraHeartbeatLost
from patchpanel.core.floors import FloorPosition
from patchpanel.core.security.camera import Camera, CameraState, CameraStateChanged
from patchpanel.core.security.camera_control import CameraControl
from patchpanel.core.security.camera_network import CameraNetwork
from patchpanel.core.topology import World
from patchpanel.core.world import NetworkInterface, PhysicalDevice, Room
from patchpanel.network.switch import Switch


@pytest.fixture
def control() -> CameraControl:
    cam = PhysicalDevice("cam", "camera", "hall", interfaces=[NetworkInterface("eth0", 100, "02:00:00:00:00:01")])
    switch = Switch(PhysicalDevice("sw", "switch", "hall", interfaces=[NetworkInterface("Gi1", 1000)]))
    world = World([Room("hall", "Hall")], devices=[cam, switch.device])
    poe = PortRef("sw", "Gi1")
    network = CameraNetwork(cam, "eth0", IPv4Address("192.0.2.10"), vlan_id=1, poe_port=poe)
    for port in (PortRef("cam", "eth0"), poe):
        world.cabling.plug(EthernetCable("lead"), port)
    camera = Camera("cam", FloorPosition("west", 0, 0, 0), 0, 90, 8, network=network)
    return CameraControl(camera, world, switch, timeout_ticks=2)


def test_cover_timeout_recovery_and_unplug(control: CameraControl) -> None:
    world = control.world
    actor = Actor("player", "hall", (2, 0))
    changes: list[CameraStateChanged] = []
    world.cabling.events.subscribe(CameraStateChanged, changes.append)
    assert not control.cover(actor)
    actor.position = (1, 0)
    assert control.cover(actor)
    world.clock.advance()
    assert not world.incidents.entries
    world.clock.advance()
    world.clock.advance()
    assert [entry.activity for entry in world.incidents.entries] == [CameraHeartbeatLost("cam", "hall", (0, 0), 0)]
    control.camera.set_state(CameraState.ONLINE, world.cabling.events)
    world.clock.advance()
    assert control.unplug(actor)
    assert not control.network.nic.interface.link_up
    assert not control.unplug(actor)
    world.clock.advance()
    world.clock.advance()
    assert world.incidents.entries[-1].activity == CameraHeartbeatLost("cam", "hall", (0, 0), 4)
    assert [event.current for event in changes] == [CameraState.TAMPERED, CameraState.ONLINE, CameraState.OFFLINE]


def test_feed_loop_requires_actor_specific_simulated_access(control: CameraControl) -> None:
    actor = Actor("player", "hall", (1, 0))
    assert not control.loop_feed(actor)
    control.network.default_credentials = False
    assert not control.claim_admin_access(actor)
    control.network.default_credentials = True
    assert control.claim_admin_access(actor)
    assert not control.loop_feed(Actor("other", "hall", (1, 0)))
    control.network.web_admin.active = False
    assert not control.loop_feed(actor)
    control.network.web_admin.active = True
    assert control.loop_feed(actor)
    assert control.camera.state is CameraState.LOOPED
    control.world.clock.advance()
    control.world.clock.advance()
    assert not control.world.incidents.entries
