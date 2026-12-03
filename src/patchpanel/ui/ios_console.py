import pygame

from patchpanel.cli.ios.parser import IncompleteCommand, InvalidInput, complete_line, format_command_error, resolve_help
from patchpanel.cli.ios.session import IosSession
from patchpanel.network.switch import Switch
from patchpanel.ui.room_map import RoomMap
from patchpanel.ui.terminal import Terminal
from patchpanel.ui.theme import ACCENT, SURFACE, TEXT


class IosConsole:
    def __init__(self, layout: RoomMap, target_id: str):
        device = next(device for device in layout.world.devices if device.id == target_id)
        if target_id not in layout.ios_devices:
            layout.ios_devices[target_id] = Switch(device)
        self.session = IosSession(device.id, switch=layout.ios_devices[target_id], cabling=layout.world.cabling)
        self.terminal = Terminal(self.execute, lambda: self.session.prompt, complete=self.complete, help_text=self.help)

    def execute(self, line: str) -> str | None:
        if not line.strip():
            return None
        try:
            return self.session.execute(line)
        except (InvalidInput, IncompleteCommand) as error:
            return format_command_error(error, line, self.session.prompt)
        except ValueError as error:
            return f"% {error}"

    def complete(self, line: str) -> str:
        switch = self.session.switch
        ports = [port.id for port in switch.device.interfaces]
        return complete_line(line, self.session.commands(), [*ports, *switch.routing.subinterfaces])

    def help(self, line: str) -> str:
        try:
            return "  ".join(resolve_help(line + "?", self.session.commands()))
        except ValueError as error:
            return f"% {error}"

    def draw(self, screen: pygame.Surface, font: pygame.font.Font) -> None:
        box = screen.get_rect().inflate(-80, -100)
        pygame.draw.rect(screen, SURFACE, box)
        pygame.draw.rect(screen, ACCENT, box, 1)
        title = font.render(f"IOS console   {self.session.hostname}     [Esc] Close", True, TEXT)
        screen.blit(title, (box.x + 12, box.y + 8))
        body = box.inflate(-16, -16)
        header = title.get_height() + 6
        body.y += header
        body.height -= header
        self.terminal.draw(screen, body)
