import pytest

from patchpanel.core.cabling import Cabling, EthernetCable, PortRef
from patchpanel.core.world import PatchPanel

pytestmark = pytest.mark.v1


def test_trace_follows_current_wiring_in_both_directions() -> None:
    cabling = Cabling()
    panel = PatchPanel("panel", "rack", {"01": None, "02": "office-jack"})
    nic = PortRef("workstation", "eth0")
    jack = PortRef("office-jack")
    front = PortRef(panel.id, "02")
    switch = PortRef("switch", "Gi0/3")
    desk_cord = EthernetCable("desk")
    rack_cord = EthernetCable("rack")

    cabling.plug(desk_cord, nic)
    assert cabling.trace_path(nic, [panel]) == (nic,)
    cabling.plug(desk_cord, jack)
    assert cabling.trace_path(nic, [panel]) == (nic, jack, front)

    cabling.plug(rack_cord, switch)
    cabling.plug(rack_cord, front)
    assert cabling.trace_path(nic, [panel]) == (nic, jack, front, switch)
    assert cabling.trace_path(switch, [panel]) == (switch, front, jack, nic)

    cabling.unplug(rack_cord, front)
    cabling.plug(rack_cord, PortRef(panel.id, "01"))
    assert cabling.trace_path(nic, [panel]) == (nic, jack, front)
    assert cabling.trace_path(switch, [panel]) == (switch, PortRef(panel.id, "01"))


def test_trace_rejects_ambiguous_rear_wiring() -> None:
    panel = PatchPanel("panel", "rack", {"01": "office-jack", "02": "office-jack"})

    with pytest.raises(ValueError, match="Ambiguous rear wiring"):
        Cabling().trace_path(PortRef("workstation", "eth0"), [panel])
