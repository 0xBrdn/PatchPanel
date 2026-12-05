import pygame

from patchpanel.core.actor import Actor, Badge
from patchpanel.core.cabling import EthernetCable, PortRef
from patchpanel.core.gadgets import BlankCard, Gadget, RogueImplant
from patchpanel.core.gadgets.cloner import RFIDCloner
from patchpanel.core.gadgets.jammer import Jammer
from patchpanel.core.topology import World
from patchpanel.ui.theme import ACCENT, SURFACE, TEXT, WARNING


class InventoryModal:
    def __init__(self, world: World, actor: Actor, room: str | None, jack: str | None = None):
        self.world = world
        self.cabling = world.cabling
        self.ports = [PortRef(j.id) for j in world.wall_jacks if j.room_id == room]
        for device in world.devices:
            if device.room_id == room:
                self.ports.extend(PortRef(device.id, interface.id) for interface in device.interfaces)
        racks = {rack.id for rack in world.racks if rack.room_id == room}
        for panel in world.panels:
            if panel.rack_id in racks:
                self.ports.extend(PortRef(panel.id, port) for port in panel.wall_jack_by_front_port)

        self.items = list(actor.inventory)
        for cable in self.cabling.connected_cables():
            if cable not in self.items and any(port in self.ports for port in self.cabling.ports_for(cable)):
                self.items.append(cable)
        self.actor = actor
        self.item = 0
        self.port = 0
        if jack is not None and PortRef(jack) in self.ports:
            self.port = self.ports.index(PortRef(jack))
            self.item = next((i for i, item in enumerate(self.items) if isinstance(item, EthernetCable)), 0)
        self.message = ""

    def handle(self, key: int) -> str | None:
        self.message = ""
        if key in (pygame.K_UP, pygame.K_DOWN) and self.items:
            self.item = (self.item + (1 if key == pygame.K_DOWN else -1)) % len(self.items)
        elif key in (pygame.K_LEFT, pygame.K_RIGHT) and self.ports:
            self.port = (self.port + (1 if key == pygame.K_RIGHT else -1)) % len(self.ports)
        elif key == pygame.K_u and self.items and isinstance(gadget := self.items[self.item], Gadget):
            if gadget.id in ("badusb", "lan_tap") or isinstance(gadget, (RFIDCloner, Jammer)):
                return "gadget_wheel"
            remaining = self.world.use_gadget(self.actor, gadget)
            if remaining is None:
                self.message = "Gadget unavailable."
            else:
                self.items[self.item] = remaining
                self.message = "Gadget used."
        elif key == pygame.K_RETURN and self.items and self.ports:
            cable = self.items[self.item]
            if not isinstance(cable, EthernetCable):
                self.message = "Select a cable to change a connection."
                return
            port = self.ports[self.port]
            try:
                if port in self.cabling.ports_for(cable):
                    self.cabling.unplug(cable, port)
                    if not self.cabling.ports_for(cable) and cable not in self.actor.inventory:
                        self.actor.inventory.append(cable)
                    self.message = "Disconnected."
                else:
                    self.cabling.plug(cable, port)
                    self.message = "Connected."
                return "cable_plugging"
            except ValueError as error:
                self.message = str(error)
        return None

    def draw(self, screen: pygame.Surface, font: pygame.font.Font) -> None:
        box = pygame.Rect(0, 0, 580, 226)
        box.center = screen.get_rect().center
        pygame.draw.rect(screen, SURFACE, box, border_radius=8)
        pygame.draw.rect(screen, ACCENT, box, 1, border_radius=8)
        item_label = "Empty inventory"
        if self.items:
            item = self.items[self.item]
            if isinstance(item, Badge):
                kind = f"Badge (level {item.level})"
            elif isinstance(item, BlankCard):
                kind = "Blank card"
            elif isinstance(item, Gadget):
                kind = "Implant" if isinstance(item, RogueImplant) else "Gadget"
                if item.uses is not None:
                    kind += f" ({item.uses} uses)"
                if item.battery is not None:
                    kind += f" ({item.battery} charge)"
            else:
                kind = "Cable"
            item_label = f"{self.item + 1}/{len(self.items)}   {kind}: {item.id}"

        port_label = "No ports in this room"
        if self.ports:
            port = self.ports[self.port]
            owner = next((c.id for c in self.cabling.connected_cables() if port in self.cabling.ports_for(c)), "Free")
            name = port.owner_id if port.port_id is None else f"{port.owner_id}/{port.port_id}"
            port_label = f"{self.port + 1}/{len(self.ports)}   {name}   [{owner}]"

        lines = [
            ("Physical inventory", ACCENT), (item_label, TEXT), (port_label, TEXT),
            ("Up/Down: item    Left/Right: port", TEXT),
            ("Enter: connect/disconnect    U: use gadget    Esc: close", TEXT), (self.message, WARNING),
        ]
        for index, (line, color) in enumerate(lines):
            text = font.render(line, True, color)
            screen.blit(text, (box.x + 18, box.y + 16 + 32 * index), (0, 0, box.width - 36, text.get_height()))
