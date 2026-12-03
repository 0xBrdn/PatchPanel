from ipaddress import IPv4Address

import pytest

from patchpanel.ad.domain import Domain
from patchpanel.core.cabling import EthernetCable, PortRef
from patchpanel.core.loader import SchemaError
from patchpanel.core.mission import MissionState, evaluate_objectives, load_objectives
from patchpanel.core.topology import World
from patchpanel.core.world import NetworkInterface, PhysicalDevice, Room
from patchpanel.network.firewall import Firewall
from patchpanel.network.switch import Switch
from patchpanel.packets.frame import L3Payload, UdpDatagram

pytestmark = pytest.mark.v1


def test_objectives_follow_simulated_state(tmp_path):
    path = tmp_path / "mission.yaml"
    path.write_text("""objectives:
  - {id: link, type: link_state, device: sw, port: p1, up: true}
  - {id: access, type: access_vlan, switch: sw, port: p1, vlan: 20}
  - {id: trunk, type: trunk_vlan, switch: sw, port: p2, native: 1, allowed: [20]}
  - {id: auth, type: dot1x_status, switch: sw, port: p1, status: unauthorized}
  - {id: block, type: packet_block, firewall: edge, destination_port: 53, protocol: 17}
  - {id: log, type: ad_event, domain: lab, event_id: 4625, account: Alice}
""")
    objectives = load_objectives(path)
    ports = [NetworkInterface(name, 1000) for name in ("p1", "p2")]
    switch = Switch(PhysicalDevice("sw", "switch", "room", interfaces=ports))
    device = PhysicalDevice("edge", "firewall", "room", interfaces=[NetworkInterface("lan", 1000), NetworkInterface("wan", 1000)])
    firewall = Firewall(device)
    domain = Domain("lab")
    world = World([Room("room", "Room")], devices=[switch.device, device])
    state = MissionState(world, {"sw": switch}, {"edge": firewall}, {"lab": domain})
    domain.record_logon("Bob", "Kerberos", failure="Locked")
    assert not any(evaluate_objectives(objectives, state).values())

    cable = EthernetCable("c1")
    world.cabling.plug(cable, PortRef("sw", "p1"))
    world.cabling.plug(cable, PortRef("edge", "lan"))
    switch.add_vlan(20, "staff")
    switch.set_access_vlan("p1", 20)
    switch.set_trunk("p2", [20])
    switch.set_dot1x_enabled("p1", True)
    firewall.set_address("lan", "192.0.2.1/24")
    firewall.forward(L3Payload(IPv4Address("198.51.100.1"), IPv4Address("192.0.2.3"), 17,
                               UdpDatagram(1000, 53)), "wan", now=1)
    domain.record_logon("alice", "Kerberos", failure="Locked")
    assert evaluate_objectives(objectives, state) == dict.fromkeys(("link", "access", "trunk", "auth", "block", "log"), True)
    world.cabling.unplug(cable, PortRef("edge", "lan"))
    assert not evaluate_objectives(objectives, state)["link"]


@pytest.mark.parametrize("records", [
    "[{type: unknown, id: x}]",
    "[{type: access_vlan, id: x, switch: sw, port: p1, vlan: 4095}]",
    "[{type: packet_block, id: x, firewall: fw, source_ip: invalid}]",
    "[{type: packet_block, id: x, firewall: fw}, {type: packet_block, id: x, firewall: fw}]",
])
def test_invalid_objectives_raise_schema_error(tmp_path, records):
    path = tmp_path / "invalid.yaml"
    path.write_text(f"objectives: {records}")
    with pytest.raises(SchemaError):
        load_objectives(path)
