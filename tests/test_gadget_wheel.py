import pygame

from patchpanel.core.cabling import EthernetCable, PortRef
from patchpanel.core.gadgets import Gadget
from patchpanel.ui.gadget_wheel import GadgetWheel
from patchpanel.ui.room_map import example_map


def test_payload_editor_validates_and_keeps_draft() -> None:
    world = example_map().world
    actor = world.actors[0]
    actor.inventory[:] = [Gadget("badusb")]
    wheel = GadgetWheel(world, actor)
    wheel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN))
    for char in "DELAY 20":
        wheel.handle(pygame.event.Event(pygame.KEYDOWN, key=ord(char), unicode=char))
    wheel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_F5))
    assert wheel.source == "DELAY 20"
    assert wheel.message == "Instructions: 1   Delay: 20 ms"


def test_tap_placement_spends_charge_only_after_valid_selection() -> None:
    world = example_map().world
    actor = world.actors[0]
    actor.inventory[:] = [Gadget("lan_tap", uses=1)]
    wheel = GadgetWheel(world, actor)
    enter = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)
    wheel.handle(enter)
    wheel.handle(enter)
    assert actor.inventory[0].uses == 1
    cable = EthernetCable("patch")
    for port in (PortRef("desk-pc", "eth0"), PortRef("desk-jack")):
        world.cabling.plug(cable, port)
    wheel.handle(enter)
    assert wheel.message == "Tap installed"
    assert actor.inventory[0].uses == 0
