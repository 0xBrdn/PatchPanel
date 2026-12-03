import pytest

from patchpanel.core.cabling import Cabling, EthernetCable, PortRef, Riser
from patchpanel.core.floors import Building, Campus, Floor
from patchpanel.core.topology import World
from patchpanel.core.world import NetworkInterface, PatchPanel, PhysicalDevice, Room, WallJack


def test_trace_crosses_panel_and_riser_in_both_directions() -> None:
    rooms = [Room("lab", "Lab"), Room("closet", "Closet")]
    campus = Campus((Building("main", (Floor(0, ("lab",)), Floor(2, ("closet",)))),))
    devices = [
        PhysicalDevice(room.id + "-host", "host", room.id, interfaces=[NetworkInterface("eth0", 1000)])
        for room in rooms
    ]
    panel = PatchPanel("panel", "rack", {"01": "desk"})
    jacks = [WallJack("desk", "lab"), WallJack("lower", "lab"), WallJack("upper", "closet")]
    world = World(rooms, panels=[panel], wall_jacks=jacks, devices=devices, campus=campus,
                  risers=(Riser("shaft", "lower", "upper"),))
    wiring = world.cabling
    path = (PortRef("lab-host", "eth0"), PortRef("desk"), PortRef("panel", "01"),
            PortRef("lower"), PortRef("upper"), PortRef("closet-host", "eth0"))
    for name, a, b in zip(("desk", "patch", "uplink"), path[::2], path[1::2], strict=True):
        cable = EthernetCable(name)
        wiring.plug(cable, a)
        wiring.plug(cable, b)

    assert wiring.trace_path(path[0]) == path
    assert wiring.trace_path(path[-1], [panel]) == path[::-1]
    assert all(device.interfaces[0].link_up for device in devices)
    wiring.set_wall_jack_admin_up("upper", False)
    assert not any(device.interfaces[0].link_up for device in devices)
    wiring.set_wall_jack_admin_up("upper", True)
    wiring.unplug(EthernetCable("uplink"), path[-1])
    assert wiring.trace_path(path[0]) == path[:-1]
    assert not any(device.interfaces[0].link_up for device in devices)


def test_riser_requires_jacks_on_distinct_floors() -> None:
    jacks = [WallJack("a", "office"), WallJack("b", "office")]
    with pytest.raises(ValueError, match="different floors"):
        World([Room("office", "Office")], wall_jacks=jacks, risers=(Riser("shaft", "a", "b"),))
    with pytest.raises(ValueError, match="Unknown wall jack"):
        Cabling(wall_jacks=jacks, risers=[Riser("shaft", "a", "missing")])


def test_riser_and_panel_cannot_share_rear_termination() -> None:
    jacks = [WallJack("a", "lab"), WallJack("b", "closet")]
    with pytest.raises(ValueError, match="Ambiguous rear wiring"):
        Cabling(wall_jacks=jacks, panels=[PatchPanel("panel", "rack", {"01": "a"})],
                risers=[Riser("shaft", "a", "b")])
