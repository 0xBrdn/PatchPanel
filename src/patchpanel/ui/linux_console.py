from os.path import commonprefix

import pygame

from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.cli.linux.state import ShellState
from patchpanel.network.host import HostNic
from patchpanel.ui.room_map import RoomMap
from patchpanel.ui.terminal import Terminal


def host_state(layout: RoomMap, target_id: str) -> ShellState:
    if target_id not in layout.linux_hosts:
        device = next(device for device in layout.world.devices if device.id == target_id)
        state = ShellState("operator", device.id, events=layout.world.cabling.events)
        for interface in device.interfaces:
            if interface.mac_address is not None:
                state.attach_interface(HostNic(interface), 32)
        layout.linux_hosts[target_id] = state
    return layout.linux_hosts[target_id]


class LinuxConsole:
    def __init__(self, layout: RoomMap, target_id: str):
        self.target_id = target_id
        self.shell = LinuxShell(host_state(layout, target_id))
        self.closed = False
        self.terminal = Terminal(self.execute, self.prompt, complete=self.complete, hidden_input=lambda: self.shell.login is not None and not self.shell.login.confirm)

    def complete(self, line: str) -> str:
        if self.shell.login is not None:
            return line
        prefix, separator, word = line.rpartition(" ")
        if separator and prefix.strip() not in ("sudo",) and not prefix.rstrip().endswith("|"):
            return line
        matches = [name for name in (*self.shell.commands, "exit") if name.startswith(word)]
        return prefix + separator + commonprefix(matches) if matches else line

    def prompt(self) -> str:
        if self.shell.login is not None:
            return ""
        state = self.shell.state
        path = "~" if state.cwd == state.env.get("HOME") else state.cwd
        return f"{state.user}@{state.hostname}:{path}$ "

    def execute(self, line: str) -> str:
        if line.strip() == "exit" and not self.shell.parents and self.shell.login is None:
            self.closed = True
            return ""
        result = self.shell.execute(line)
        return result.stdout + result.stderr

    def draw(self, screen: pygame.Surface, font: pygame.font.Font) -> None:
        self.terminal.draw_overlay(screen, font, f"Linux shell   {self.shell.state.hostname}")
