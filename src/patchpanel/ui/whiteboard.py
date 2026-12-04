from dataclasses import dataclass
from math import cos, pi, sin

import pygame

from patchpanel.core.events import PortRef
from patchpanel.core.topology import World
from patchpanel.ui.theme import ACCENT, BACKGROUND, SURFACE, TEXT


@dataclass(frozen=True)
class NetworkDiagram:
    devices: tuple[str, ...]
    links: tuple[tuple[PortRef, PortRef], ...]

    @classmethod
    def capture(cls, world: World) -> "NetworkDiagram":
        ports = {PortRef(device.id, nic.id) for device in world.devices for nic in device.interfaces}
        links = []
        for port in sorted(ports, key=lambda p: (p.owner_id, p.port_id)):
            peer = world.cabling.trace_path(port)[-1]
            if peer in ports and (port.owner_id, port.port_id) < (peer.owner_id, peer.port_id):
                links.append((port, peer))
        return cls(tuple(sorted(device.id for device in world.devices)), tuple(links))


class Whiteboard:
    def __init__(self, world: World) -> None:
        self.world = world
        self.snapshot = NetworkDiagram.capture(world)
        self.live = True

    @property
    def diagram(self) -> NetworkDiagram:
        return NetworkDiagram.capture(self.world) if self.live else self.snapshot

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key == pygame.K_TAB:
            self.live = not self.live

    def draw(self, screen: pygame.Surface, font: pygame.font.Font) -> None:
        diagram = self.diagram
        panel = screen.get_rect().inflate(-48, -64)
        screen.fill(SURFACE, panel)
        version = "Live topology" if self.live else "Archived topology"
        screen.blit(font.render(f"Network whiteboard   {version}", True, TEXT), (panel.x + 12, panel.y + 10))
        points = {}
        for i, device in enumerate(diagram.devices):
            angle = 2 * pi * i / len(diagram.devices)
            points[device] = (round(panel.centerx + panel.width * .32 * cos(angle)),
                              round(panel.centery + panel.height * .32 * sin(angle)))
        for left, right in diagram.links:
            pygame.draw.line(screen, ACCENT, points[left.owner_id], points[right.owner_id], 2)
        for device, center in points.items():
            label = font.render(device, True, TEXT, BACKGROUND)
            rect = label.get_rect(center=center)
            pygame.draw.rect(screen, ACCENT, rect.inflate(10, 8), 1)
            screen.blit(label, rect)
        hint = font.render("[Tab] Switch diagram    [Esc] Close", True, TEXT)
        screen.blit(hint, (panel.x + 12, panel.bottom - hint.get_height() - 10))
