from pathlib import Path

import pytest

pygame = pytest.importorskip("pygame")

from patchpanel.cli.ios.session import IosSession
from patchpanel.core.cabling import PortRef
from patchpanel.core.mission_monitor import Outcome
from patchpanel.core.mission_score import score_mission
from patchpanel.ui.inventory import InventoryModal
from patchpanel.ui.menu import scenarios

pytestmark = pytest.mark.v1


def test_small_office_cabling_and_vlan_repair():
    root = Path(__file__).resolve().parents[1] / "scenarios"
    chapter = next(s for s in scenarios(root) if s.path and s.path.name.startswith("01-small-office") and "addon" not in s.path.name)
    layout, mission = chapter.start("Blue")
    assert mission.outcome == Outcome.RUNNING
    assert not any(mission.results.values())

    inventory = InventoryModal(layout.world, layout.world.actors[0], "office", "J1")
    inventory.handle(pygame.K_RETURN)
    desk = PortRef("desk-pc", "eth0")
    steps = (inventory.ports.index(desk) - inventory.port) % len(inventory.ports)
    for _ in range(steps):
        inventory.handle(pygame.K_RIGHT)
    inventory.handle(pygame.K_RETURN)
    assert layout.world.cabling.trace_path(desk) == (desk, PortRef("J1"), PortRef("PP1", "A1"), PortRef("SW1", "Gi0/1"))
    assert mission.advance(1000) == Outcome.RUNNING
    assert sum(mission.results.values()) == 2

    session = IosSession("SW1", switch=layout.ios_devices["SW1"], cabling=layout.world.cabling)
    for command in ("enable", "configure terminal", "vlan 20", "name Staff", "exit",
                    "interface Gi0/1", "switchport access vlan 20", "end"):
        session.execute(command)
    assert mission.advance(1000) == Outcome.WON
    assert score_mission(mission).percent == 100
    assert not any(chapter.start("Blue")[1].results.values())
