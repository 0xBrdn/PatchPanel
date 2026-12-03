import pytest

from patchpanel.core.world import PatchPanel, WallJack

pytestmark = pytest.mark.v1


def test_front_ports_identify_the_wall_jacks_wired_to_the_rear() -> None:
    office = WallJack("office-a", "office")
    lobby = WallJack("lobby-b", "lobby")
    panel = PatchPanel("panel-a", "rack-a", {"01": lobby.id, "02": None, "03": office.id})

    assert panel.wall_jack_by_front_port["01"] == lobby.id
    assert panel.wall_jack_by_front_port["02"] is None
    assert panel.wall_jack_by_front_port["03"] == office.id
