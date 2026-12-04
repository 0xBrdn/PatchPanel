import re
from collections.abc import Callable, Mapping
from copy import copy
from dataclasses import dataclass, field

from patchpanel.cli.linux.state import ShellState


_TOKEN = re.compile(r"""\s+|&&|>>|[|;>]|(?:[^\s|;&>'"\\]+|'[^']*'|"(?:[^"\\]|\\.)*"|\\.)+""", re.DOTALL)
_VARIABLE = re.compile(r"\$(?:\{([A-Za-z_]\w*)\}|([A-Za-z_]\w*)|(\?))", re.ASCII)
_NAME = re.compile(r"[A-Za-z_]\w*\Z", re.ASCII)


def _word(raw: str, env: Mapping[str, str] | None, status: int = 0) -> str:
    pieces = []
    quote = ""
    index = 0
    while index < len(raw):
        char = raw[index]
        index += 1
        if char in ("'", '"') and quote in ("", char):
            quote = "" if quote else char
        elif char == "\\" and quote != "'" and (not quote or raw[index] in '\\"$'):
            pieces.append(raw[index])
            index += 1
        elif char == "$" and quote != "'" and env is not None and (match := _VARIABLE.match(raw, index - 1)):
            name = match[1] or match[2]
            pieces.append(str(status) if match[3] else env.get(name, ""))
            index = match.end()
        else:
            pieces.append(char)
    return "".join(pieces)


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


@dataclass
class _Stage:
    words: list[str] = field(default_factory=list)
    redirects: list[tuple[str, str]] = field(default_factory=list)


def _parse(line: str) -> list[tuple[str, list[_Stage]]]:
    groups = []
    pipeline = [_Stage()]
    condition = ";"
    redirect = ""
    position = 0
    while position < len(line):
        match = _TOKEN.match(line, position)
        if match is None:
            raise ValueError("Invalid operator, unclosed quote or trailing escape")
        token = match.group()
        position = match.end()
        if token.isspace():
            continue
        stage = pipeline[-1]
        if redirect:
            if token in ("|", ";", "&&", ">", ">>"):
                raise ValueError("Expected a redirection target")
            stage.redirects.append((redirect, token))
            redirect = ""
        elif token in (">", ">>"):
            redirect = token
        elif token in ("|", ";", "&&"):
            if not stage.words:
                raise ValueError("Expected a command")
            if token == "|":
                pipeline.append(_Stage())
            else:
                groups.append((condition, pipeline))
                condition, pipeline = token, [_Stage()]
        else:
            stage.words.append(token)
    if redirect or (not pipeline[-1].words and (len(pipeline) > 1 or condition == "&&" or pipeline[-1].redirects)):
        raise ValueError("Incomplete command")
    if pipeline[-1].words:
        groups.append((condition, pipeline))
    return groups


def parse_pipeline(line: str) -> tuple[Command, ...]:
    groups = _parse(line)
    if len(groups) > 1 or any(stage.redirects for _, stages in groups for stage in stages):
        raise ValueError("Expected a single pipeline")
    return tuple(Command(_word(stage.words[0], None), tuple(_word(w, None) for w in stage.words[1:]))
                 for _, stages in groups for stage in stages)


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
            from patchpanel.cli.linux.ufw import ufw
            from patchpanel.cli.linux.iptables import iptables
            from patchpanel.cli.linux.filesystem import COMMANDS
            from patchpanel.cli.linux.network import ip, macchanger, ss
            from patchpanel.cli.linux.netscan import netscan
            from patchpanel.cli.linux.services import journalctl, systemctl
            from patchpanel.cli.linux.tcpdump import tcpdump
            from patchpanel.cli.linux.wpa import wpa_cli

            commands = {**COMMANDS, "iptables": iptables, "ufw": ufw, "ip": ip, "ss": ss, "ping": ping, "traceroute": traceroute,
                        "dig": dig, "nslookup": nslookup, "systemctl": systemctl, "journalctl": journalctl,
                        "tcpdump": tcpdump, "wpa_cli": wpa_cli, "netscan": netscan, "nmap": netscan,
                        "macchanger": macchanger, "ldapsearch": directory_command,
                        "kerberoast": directory_command, "lateral-login": directory_command}
        self.state = state
        self.commands = dict(commands)
        self.last_exit_code = 0
        self.history: list[str] = []

    def _run(self, state: ShellState, stage: _Stage, stdin: str) -> CommandResult:
        words = [_word(word, state.env, self.last_exit_code) for word in stage.words]
        target = None
        for operator, raw in stage.redirects:
            path = _word(raw, state.env, self.last_exit_code)
            try:
                target = state.output_file(path)
            except OSError as error:
                return CommandResult(stderr=f"{path}: {error.strerror or type(error).__name__}\n", exit_code=1)
            if operator == ">":
                target.content = ""

        assignments = {}
        while words and "=" in words[0]:
            key, value = words[0].split("=", 1)
            if not _NAME.fullmatch(key):
                break
            assignments[key] = value
            words.pop(0)
        elevated = words[:1] == ["sudo"]
        if elevated:
            words.pop(0)
            if words[:1] == ["--"]:
                words.pop(0)
            if not words or (state.user != "root" and not state.sudo_allowed):
                return CommandResult(stderr="sudo: missing command or permission denied\n", exit_code=1)
        if elevated or (assignments and words):
            state = copy(state)
            state.env = state.env.copy()
        if elevated:
            state.env.update(USER="root", HOME="/root", SUDO_USER=state.user)
            state.user = "root"
        state.env.update(assignments)
        result = self._dispatch(state, words, stdin) if words else CommandResult()
        if target is not None:
            target.content += result.stdout
            return CommandResult(stderr=result.stderr, exit_code=result.exit_code)
        return result

    def _dispatch(self, state: ShellState, words: list[str], stdin: str) -> CommandResult:
        name, *args = words
        if name == "history":
            return CommandResult("".join(f"{n:5}  {line}\n" for n, line in enumerate(self.history, 1)))
        if name == "whoami":
            return CommandResult(state.user + "\n")
        if name in ("env", "export") and not args:
            return CommandResult("".join(f"{k}={v}\n" for k, v in sorted(state.env.items())))
        if name in ("export", "unset"):
            for arg in args:
                key, sep, value = arg.partition("=")
                if not _NAME.fullmatch(key) or (sep and name == "unset"):
                    return CommandResult(stderr=f"{name}: invalid variable name\n", exit_code=1)
                if name == "unset":
                    state.env.pop(key, None)
                elif sep:
                    state.env[key] = value
                else:
                    state.env.setdefault(key, "")
            return CommandResult()
        handler = self.commands.get(name)
        if handler is None:
            return CommandResult(stderr=f"{name}: command not found\n", exit_code=127)
        return handler(state, Command(name, tuple(args)), stdin)

    def execute(self, line: str) -> CommandResult:
        if line.strip():
            self.history.append(line)
        try:
            groups = _parse(line)
        except ValueError as error:
            self.last_exit_code = 2
            return CommandResult(stderr=f"Syntax error: {error}\n", exit_code=2)
        output, errors = [], []
        for condition, stages in groups:
            if condition == "&&" and self.last_exit_code:
                continue
            result = CommandResult()
            for stage in stages:
                state = self.state
                if len(stages) > 1:
                    state = copy(state)
                    state.env = state.env.copy()
                result = self._run(state, stage, result.stdout)
                errors.append(result.stderr)
            output.append(result.stdout)
            self.last_exit_code = result.exit_code
        return CommandResult("".join(output), "".join(errors), self.last_exit_code)
