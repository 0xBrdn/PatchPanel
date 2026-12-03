import pytest

pygame = pytest.importorskip("pygame")

from patchpanel.core.cabling import EthernetCable, PortRef
from patchpanel.ui.inventory import InventoryModal
from patchpanel.ui.room_map import example_map

pytestmark = pytest.mark.v1


def test_cabling_from_inventory():
    world = example_map().world
    actor = world.actors[0]
    cable = actor.inventory[0]
    modal = InventoryModal(world, actor, "office", "desk-jack")
    modal.handle(pygame.K_RETURN)
    assert world.cabling.ports_for(cable) == (PortRef("desk-jack"),)
    modal.handle(pygame.K_LEFT)
    modal.handle(pygame.K_RETURN)
    assert world.cabling.ports_for(cable) == (PortRef("desk-jack"), PortRef("jack"))
    for _ in range(2):
        modal.handle(pygame.K_DOWN)
        modal.handle(pygame.K_RETURN)
        assert len(world.cabling.ports_for(cable)) == 2
    modal.handle(pygame.K_DOWN)
    modal.handle(pygame.K_RETURN)
    assert world.cabling.ports_for(cable) == (PortRef("desk-jack"),)


def test_occupied_port_and_recovery_of_installed_cable():
    world = example_map().world
    actor = world.actors[0]
    installed = EthernetCable("installed")
    world.cabling.plug(installed, PortRef("jack"))
    modal = InventoryModal(world, actor, "office", "jack")
    modal.handle(pygame.K_RETURN)
    assert "occupied" in modal.message
    modal.handle(pygame.K_UP)
    modal.handle(pygame.K_RETURN)
    assert installed in actor.inventory
    assert not world.cabling.ports_for(installed)
