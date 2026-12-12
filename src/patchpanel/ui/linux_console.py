from os.path import commonprefix

import pygame

from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.ui.scenario_state import host_state
from patchpanel.ui.room_map import RoomMap
from patchpanel.ui.terminal import Terminal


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
