import re
from collections.abc import Callable, Mapping
from copy import copy
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from patchpanel.cli.linux.ssh import Login

from patchpanel.cli.linux.state import ShellState
from patchpanel.core.detection.tool_noise import ToolObserved, tool_profiles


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
            from patchpanel.cli.linux.utilities import COMMANDS as UTILITIES
            from patchpanel.cli.linux.network import ip, macchanger, ss
            from patchpanel.cli.linux.netscan import netscan
            from patchpanel.cli.linux.curl import curl
            from patchpanel.cli.linux.openssl import openssl
            from patchpanel.cli.linux.ssh import keygen
            from patchpanel.cli.linux.services import journalctl, systemctl
            from patchpanel.cli.linux.tcpdump import tcpdump
            from patchpanel.cli.linux.wpa import wpa_cli

            commands = {**COMMANDS, **UTILITIES, "curl": curl, "openssl": openssl, "ssh-keygen": keygen, "iptables": iptables, "ufw": ufw, "ip": ip, "ss": ss, "ping": ping, "traceroute": traceroute,
                        "dig": dig, "nslookup": nslookup, "systemctl": systemctl, "journalctl": journalctl,
                        "tcpdump": tcpdump, "wpa_cli": wpa_cli, "netscan": netscan, "nmap": netscan,
                        "macchanger": macchanger, "ldapsearch": directory_command,
                        "kerberoast": directory_command, "lateral-login": directory_command,
                        "smbclient.py": directory_command}
        self.parents: list[tuple[ShellState, list[str]]] = []
        self.login: Login | None = None
        self.cron_edit: tuple[ShellState, list[str]] | None = None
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
        if name == "crontab":
            source = state.cron.tables.get(state.user)
            if args == ["-l"]:
                if source is None:
                    return CommandResult(stderr=f"No crontab for {state.user}\n", exit_code=1)
                return CommandResult(source)
            if args == ["-e"]:
                self.cron_edit = (state, (source or "").splitlines())
                return CommandResult((source or "") + "Append entries, :clear, :wq to save, or :q! to cancel.\n")
            return CommandResult(stderr="Usage: crontab -e|-l\n", exit_code=2)
        if name == "help":
            return CommandResult("  ".join(sorted(set(self.commands) | {"history", "env", "whoami", "printenv", "exit"})) + "\n")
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
        state.edr.report("process_started", name)
        result = handler(state, Command(name, tuple(args)), stdin)
        if state.events is not None and (profile := tool_profiles().get(name)) is not None:
            state.events.publish(ToolObserved(state.hostname, name, profile))
        return result

    def _login_step(self, answer: str | None = None) -> CommandResult:
        login = self.login
        assert login is not None
        if (login.server.edr.isolated or self.state.edr.isolated or login.server.ssh_host_key != login.host_key
                or not login.server.services["sshd.service"].active):
            self.login = None
            return CommandResult(stderr="ssh: connection closed\n", exit_code=255)
        if login.confirm:
            if answer is None:
                return CommandResult(f"Trust {login.host} host key {login.host_key} (yes/no)?\n")
            if answer != "yes":
                self.login = None
                return CommandResult(stderr="ssh: host key verification failed\n", exit_code=255)
            login.known_hosts.content += f"{login.host} {login.host_key}\n"
            login.confirm = False
            answer = None
        if not login.authenticated(answer):
            if answer is None:
                return CommandResult("Password:\n")
            self.login = None
            return CommandResult(stderr="ssh: permission denied\n", exit_code=255)
        remote = login.session()
        self.login = None
        if login.transfer is not None:
            try:
                login.transfer.copy(login, remote)
            except (OSError, ValueError, KeyError) as error:
                return CommandResult(stderr=f"scp: {error}\n", exit_code=1)
            return CommandResult()
        self.parents.append((self.state, self.history))
        self.state, self.history = remote, []
        return CommandResult()

    def execute(self, line: str) -> CommandResult:
        if self.parents and (self.state.edr.isolated or any(parent.edr.isolated for parent, _ in self.parents)):
            self.state, self.history = self.parents[0]
            self.parents.clear()
            self.login = self.cron_edit = None
            self.last_exit_code = 255
            return CommandResult(stderr="ssh: connection closed\n", exit_code=255)
        if self.cron_edit is not None:
            state, lines = self.cron_edit
            if line == ":clear":
                lines.clear()
            elif line == ":q!":
                self.cron_edit = None
            elif line == ":wq":
                def run(command: str) -> None:
                    job = copy(state)
                    home = "/root" if job.user == "root" else job.login_home
                    job.env = {"HOME": home, "USER": job.user, "PWD": home, "PATH": "/usr/bin:/bin"}
                    job._cwd = home
                    LinuxShell(job, self.commands).execute(command)

                try:
                    state.cron.install(state.user, "".join(entry + "\n" for entry in lines), run)
                    state.edr.report("crontab_updated", state.user)
                except ValueError as error:
                    self.last_exit_code = 1
                    return CommandResult(stderr=f"crontab: {error}\n", exit_code=1)
                self.cron_edit = None
            else:
                lines.extend(line.splitlines() or [""])
            self.last_exit_code = 0
            return CommandResult()
        if self.login is not None:
            result = self._login_step(line)
            self.last_exit_code = result.exit_code
            return result
        if line.strip():
            self.history.append(line)
        if self.parents and line.strip() == "exit":
            self.state, self.history = self.parents.pop()
            self.last_exit_code = 0
            return CommandResult()
        try:
            groups = _parse(line)
        except ValueError as error:
            self.last_exit_code = 2
            return CommandResult(stderr=f"Syntax error: {error}\n", exit_code=2)
        if len(groups) == 1 and len(groups[0][1]) == 1:
            stage = groups[0][1][0]
            args = [_word(raw, self.state.env, self.last_exit_code) for raw in stage.words]
            if args and args[0] in ("ssh", "scp") and not stage.redirects:
                from patchpanel.cli.linux.scp import Transfer
                from patchpanel.cli.linux.ssh import Login

                try:
                    transfer = None
                    if args[0] == "scp":
                        destination, transfer = Transfer.parse(args[1:])
                    elif len(args) == 2 and not args[1].startswith("-"):
                        destination = args[1]
                    else:
                        raise ValueError("Expected ssh [user@]host")
                    self.login = Login.connect(self.state, destination)
                    self.login.transfer = transfer
                    result = self._login_step()
                except (ValueError, OSError, KeyError) as error:
                    result = CommandResult(stderr=f"{args[0]}: {error}\n", exit_code=255)
                self.last_exit_code = result.exit_code
                return result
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
