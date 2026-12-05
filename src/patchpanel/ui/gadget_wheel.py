from math import cos, sin, tau

import pygame

from patchpanel.core.actor import Actor
from patchpanel.core.cabling import EthernetCable
from patchpanel.core.events import PortRef
from patchpanel.core.gadgets import Gadget
from patchpanel.core.gadgets.cloner import RFIDCloner
from patchpanel.core.gadgets.jammer import Jammer
from patchpanel.core.gadgets.lan_tap import LanTap
from patchpanel.core.gadgets.payload import PayloadSyntaxError, parse_payload
from patchpanel.core.npc import NPC
from patchpanel.core.topology import World
from patchpanel.packets.capture import CaptureBuffer
from patchpanel.ui.room_map import TILE
from patchpanel.ui.theme import ACCENT, BACKGROUND, SURFACE, TEXT


class GadgetWheel:
    def __init__(self, world: World, actor: Actor) -> None:
        self.world = world
        self.actor = actor
        self.index = 0
        self.mode = "wheel"
        self.source = ""
        self.message = ""
        self.cable_index = self.port_index = 0
        self.scanning = False

    @property
    def gadgets(self) -> list[Gadget]:
        return [item for item in self.actor.inventory if isinstance(item, Gadget)]

    def tap_targets(self) -> tuple[list[EthernetCable], list[PortRef]]:
        ports = [PortRef(d.id, p.id) for d in self.world.devices if d.room_id == self.actor.room_id for p in d.interfaces]
        racks = {r.id for r in self.world.racks if r.room_id == self.actor.room_id}
        owners = {p.owner_id for p in ports} | {j.id for j in self.world.wall_jacks if j.room_id == self.actor.room_id}
        owners.update(p.id for p in self.world.panels if p.rack_id in racks)
        wiring = self.world.cabling
        cables = [c for c in wiring.connected_cables() if len(wiring.ports_for(c)) == 2
                  and any(p.owner_id in owners for p in wiring.ports_for(c))]
        return cables, ports

    def handle(self, event: pygame.event.Event) -> None:
        items = self.gadgets
        if event.type != pygame.KEYDOWN or not items:
            return
        gadget = items[self.index % len(items)]
        if self.mode == "editor":
            if event.key == pygame.K_F5:
                try:
                    summary = parse_payload(self.source)
                except PayloadSyntaxError as error:
                    self.message = str(error)
                else:
                    self.message = f"Instructions: {summary.instructions}   Delay: {summary.delay_ms} ms"
            elif event.key == pygame.K_BACKSPACE:
                self.source = self.source[:-1]
            elif event.key == pygame.K_RETURN:
                self.source += "\n"
            elif text := getattr(event, "unicode", ""):
                if text.isprintable():
                    self.source += text
            return
        if self.mode == "placement":
            cables, ports = self.tap_targets()
            if not cables or not ports:
                self.message = "A connected cable and a monitor interface are required"
            elif event.key == pygame.K_TAB:
                self.port_index += 1
            elif event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                self.cable_index += 1 if event.key == pygame.K_RIGHT else -1
            elif event.key == pygame.K_RETURN and gadget.consume() is not None:
                port = ports[self.port_index % len(ports)]
                capture = CaptureBuffer(128)
                capture.attach(port)
                try:
                    self.world.cabling.splice_tap(cables[self.cable_index % len(cables)],
                                                  LanTap(gadget.id, port, capture), self.world.clock)
                except ValueError as error:
                    self.message = str(error)
                else:
                    self.world.use_gadget(self.actor, gadget)
                    self.mode, self.message = "wheel", "Tap installed"
            return
        if event.key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.index = (self.index + (1 if event.key == pygame.K_RIGHT else -1)) % len(items)
            self.message = ""
        elif event.key == pygame.K_RETURN:
            if gadget.id == "badusb":
                self.mode = "editor"
            elif gadget.id == "lan_tap":
                self.mode = "placement"
            elif isinstance(gadget, RFIDCloner):
                self._scan(gadget)
            else:
                self.message = "Activated" if self.world.use_gadget(self.actor, gadget) else "Unavailable"

    def _scan(self, gadget: RFIDCloner) -> None:
        if self.scanning:
            return

        def progress(ticks: int | None) -> None:
            self.scanning = ticks is not None and ticks < gadget.dwell_ticks
            self.message = "Contact lost" if ticks is None else f"RFID scan {ticks * 100 // gadget.dwell_ticks}%"

        for target in self.world.actors:
            if isinstance(target, NPC) and target.room_id == self.actor.room_id:
                for badge in target.badge_ids:
                    for door in self.world.doors:
                        if door.controller and gadget.start(self.world, self.actor, target, badge,
                                                            door.controller.registry, progress=progress):
                            progress(0)
                            return
        self.message = "No eligible badge in range"

    def draw(self, screen: pygame.Surface, font: pygame.font.Font) -> None:
        items = self.gadgets
        gadget = items[self.index % len(items)] if items else None
        if self.mode == "wheel" and isinstance(gadget, Jammer):
            x, y = self.actor.position
            pygame.draw.circle(screen, ACCENT, (x * TILE + TILE // 2, y * TILE + TILE // 2),
                               round(gadget.radius_tiles * TILE), 2)
        box = pygame.Rect(0, 0, 430, 280)
        box.bottomright = screen.get_rect().bottomright
        screen.fill(BACKGROUND, box)
        lines = ["Gadget wheel   [Left/Right] Select   [Enter] Use"]
        if self.mode == "editor":
            lines = ["Payload editor   [F5] Validate", *self.source.split("\n")[-8:]]
        elif self.mode == "placement":
            cables, ports = self.tap_targets()
            lines = ["Tap placement   [Enter] Install",
                     "[Left/Right] Cable   " + (cables[self.cable_index % len(cables)].id if cables else "None")]
            if ports:
                port = ports[self.port_index % len(ports)]
                lines.append(f"[Tab] Monitor   {port.owner_id}/{port.port_id}")
        elif items:
            for i, item in enumerate(items):
                angle = tau * i / len(items)
                center = box.centerx + round(132 * cos(angle)), box.centery + round(66 * sin(angle))
                label = font.render(item.id, True, ACCENT if item is gadget else TEXT, SURFACE)
                screen.blit(label, label.get_rect(center=center))
        else:
            lines.append("No gadgets in inventory")
        for i, line in enumerate(lines):
            screen.blit(font.render(line, True, TEXT), (box.x + 10, box.y + 8 + i * font.get_linesize()))
        screen.blit(font.render(self.message, True, ACCENT), (box.x + 10, box.bottom - 30))
