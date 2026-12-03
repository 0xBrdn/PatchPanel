import pytest

from patchpanel.core.cabling import Cabling, EthernetCable, PortRef

pytestmark = pytest.mark.v1


def test_unplugging_one_end_leaves_the_other_connected() -> None:
    wiring = Cabling()
    cable = EthernetCable("desk-cord")
    nic = PortRef("desk-pc", "eth0")
    jack = PortRef("office-jack")
    wiring.plug(cable, nic)
    wiring.plug(cable, jack)

    wiring.unplug(cable, jack)
    assert wiring.ports_for(cable) == (nic,)
    replacement = EthernetCable("spare")
    wiring.plug(replacement, jack)
    assert wiring.ports_for(replacement) == (jack,)


@pytest.mark.parametrize("cable_id", ["first", "second"])
def test_occupied_port_rejects_another_plug(cable_id: str) -> None:
    wiring = Cabling()
    port = PortRef("panel", "01")
    original = EthernetCable("first")
    wiring.plug(original, port)

    with pytest.raises(ValueError, match="occupied"):
        wiring.plug(EthernetCable(cable_id), port)
    assert wiring.ports_for(original) == (port,)


def test_full_cable_rejects_a_third_port() -> None:
    wiring = Cabling()
    cable = EthernetCable("uplink")
    first, second = PortRef("switch-a", "01"), PortRef("switch-b", "01")
    wiring.plug(cable, first)
    wiring.plug(cable, second)

    with pytest.raises(ValueError, match="Both ends"):
        wiring.plug(cable, PortRef("switch-c", "01"))
    assert wiring.ports_for(cable) == (first, second)


def test_unplug_requires_the_attached_cable() -> None:
    wiring = Cabling()
    jack = PortRef("office-jack")
    cable = EthernetCable("desk-cord")
    wiring.plug(cable, jack)

    with pytest.raises(ValueError, match="not plugged"):
        wiring.unplug(EthernetCable("spare"), jack)
    assert wiring.ports_for(cable) == (jack,)
    wiring.unplug(cable, jack)
    with pytest.raises(ValueError, match="not plugged"):
        wiring.unplug(cable, jack)
