import re
import shlex
from collections.abc import Callable, Mapping
from copy import copy
from dataclasses import dataclass

from patchpanel.cli.linux.state import ShellState


_TOKEN = re.compile(r"""\s+|\||(?:[^\s|'"\\]+|'[^']*'|"(?:[^"\\]|\\.)*"|\\.)+""", re.DOTALL)


@dataclass(frozen=True)
class Command:
    name: str
    args: tuple[str, ...]

    @property
    def flags(self) -> tuple[str, ...]:
        flags = []
        for arg in self.args:
            if arg == "--":
                break
            if arg.startswith("-") and arg != "-":
                flags.append(arg)
        return tuple(flags)


def parse_pipeline(line: str) -> tuple[Command, ...]:
    commands = []
    words: list[str] = []
    position = 0
    while position < len(line):
        match = _TOKEN.match(line, position)
        if match is None:
            raise ValueError("Unclosed quote or trailing escape")
        token = match.group()
        position = match.end()
        if token.isspace():
            continue
        if token == "|":
            if not words:
                raise ValueError("Expected a command before pipe")
            commands.append(Command(words[0], tuple(words[1:])))
            words.clear()
        else:
            words.extend(shlex.split(token))
    if words:
        commands.append(Command(words[0], tuple(words[1:])))
    elif commands:
        raise ValueError("Expected a command after pipe")
    return tuple(commands)


@dataclass(frozen=True)
class CommandResult:
    stdout: str = ""
    stderr: str = ""
    exit_code: int = 0


type Handler = Callable[[ShellState, Command, str], CommandResult]


class LinuxShell:
    def __init__(self, state: ShellState, commands: Mapping[str, Handler] | None = None) -> None:
        if commands is None:
            from patchpanel.cli.linux.diagnostics import dig, nslookup, ping, traceroute
            from patchpanel.cli.linux.directory import directory_command
            from patchpanel.cli.linux.filesystem import COMMANDS
            from patchpanel.cli.linux.network import ip, macchanger, ss
            from patchpanel.cli.linux.netscan import netscan
            from patchpanel.cli.linux.services import journalctl, systemctl
            from patchpanel.cli.linux.tcpdump import tcpdump
            from patchpanel.cli.linux.wpa import wpa_cli

            commands = {**COMMANDS, "ip": ip, "ss": ss, "ping": ping, "traceroute": traceroute,
                        "dig": dig, "nslookup": nslookup, "systemctl": systemctl, "journalctl": journalctl,
                        "tcpdump": tcpdump, "wpa_cli": wpa_cli, "netscan": netscan, "nmap": netscan,
                        "macchanger": macchanger, "ldapsearch": directory_command,
                        "kerberoast": directory_command, "lateral-login": directory_command}
        self.state = state
        self.commands = dict(commands)
        self.last_exit_code = 0

    def execute(self, line: str) -> CommandResult:
        try:
            pipeline = parse_pipeline(line)
        except ValueError as error:
            self.last_exit_code = 2
            return CommandResult(stderr=f"Syntax error: {error}\n", exit_code=2)
        if not pipeline:
            return CommandResult(exit_code=self.last_exit_code)

        result = CommandResult()
        errors = []
        for command in pipeline:
            handler = self.commands.get(command.name)
            if handler is None:
                result = CommandResult(stderr=f"{command.name}: command not found\n", exit_code=127)
            else:
                state = self.state
                if len(pipeline) > 1:
                    state = copy(state)
                    state.env = state.env.copy()
                result = handler(state, command, result.stdout)
            errors.append(result.stderr)
        self.last_exit_code = result.exit_code
        return CommandResult(result.stdout, "".join(errors), result.exit_code)
