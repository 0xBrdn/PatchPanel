from collections.abc import Callable
from dataclasses import dataclass

from patchpanel.bridge.completion import BUILTINS, shell_options, switch_options
from patchpanel.bridge.schema import Event as BridgeEvent
from patchpanel.bridge.schema import TerminalComplete, TerminalHelp, TerminalInput
from patchpanel.bridge.snapshot import SCHEMA_VERSION
from patchpanel.cli.ios.parser import (
    IncompleteCommand,
    InvalidInput,
    format_command_error,
    resolve_help,
)
from patchpanel.cli.ios.session import IosSession
from patchpanel.cli.linux.parser import LinuxShell


def _linux_prompt(shell: LinuxShell) -> str:
    if shell.login is not None:
        return "Confirm: " if shell.login.confirm else "Password: "
    state = shell.state
    path = "~" if state.cwd == state.env.get("HOME") else state.cwd
    return f"{state.user}@{state.hostname}:{path}$ "


@dataclass
class _LinuxEndpoint:
    shell: LinuxShell
    closed: bool = False

    @property
    def prompt(self) -> str:
        return "" if self.closed else _linux_prompt(self.shell)

    def execute(self, line: str) -> tuple[str, str, bool]:
        if self.closed:
            return "", "", True
        if line.strip() == "exit" and not self.shell.parents and self.shell.login is None:
            self.closed = True
            return "", "", True
        result = self.shell.execute(line)
        return result.stdout + result.stderr, self.prompt, False


@dataclass
class _IosEndpoint:
    session: IosSession

    @property
    def closed(self) -> bool:
        return self.session.mode is None

    @property
    def prompt(self) -> str:
        return self.session.prompt

    def execute(self, line: str) -> tuple[str, str, bool]:
        if self.closed:
            return "", "", True
        try:
            output = self.session.execute(line) or ""
        except (InvalidInput, IncompleteCommand) as exc:
            output = format_command_error(exc, line, self.session.prompt)
        except ValueError as exc:
            output = f"% {exc}"
        return output, self.session.prompt, self.closed


class TerminalChannel:
    """Stream IOS and Linux CLI session input/output as bridge TerminalOutput events."""

    def __init__(
        self,
        *,
        on_output: Callable[[BridgeEvent], None] | None = None,
        seq_source: Callable[[], int] | None = None,
    ) -> None:
        self._endpoints: dict[str, _IosEndpoint | _LinuxEndpoint] = {}
        self._on_output = on_output
        self._seq_source = seq_source
        self._seq = 0
        self.team_commands: tuple[str, ...] = ()
        self.on_team_command: Callable[[str, list[str]], str] | None = None

    def register_ios(self, device_id: str, session: IosSession) -> None:
        self._endpoints[device_id] = _IosEndpoint(session)

    def register_linux(self, device_id: str, shell: LinuxShell) -> None:
        self._endpoints[device_id] = _LinuxEndpoint(shell)

    def is_open(self, device_id: str) -> bool:
        endpoint = self._endpoints.get(device_id)
        return endpoint is not None and not endpoint.closed

    def _next_seq(self) -> int:
        if self._seq_source is not None:
            return self._seq_source()
        seq = self._seq
        self._seq += 1
        return seq

    def _emit(self, device_id: str, output: str, prompt: str, closed: bool) -> BridgeEvent:
        event = BridgeEvent(
            SCHEMA_VERSION,
            self._next_seq(),
            "TerminalOutput",
            {
                "device_id": device_id,
                "output": output,
                "prompt": prompt,
                "closed": closed,
            },
        )
        if self._on_output is not None:
            self._on_output(event)
        return event

    def open_session(self, device_id: str) -> BridgeEvent:
        """Emit the current prompt for a registered device session."""
        endpoint = self._endpoints.get(device_id)
        if endpoint is None:
            raise ValueError(f"Unknown terminal device: {device_id}")
        return self._emit(device_id, "", endpoint.prompt, endpoint.closed)

    def _team_enabled(self, endpoint: _LinuxEndpoint | _IosEndpoint) -> bool:
        if not self.on_team_command or endpoint.closed:
            return False
        return isinstance(endpoint, _LinuxEndpoint) and (
            endpoint.shell.login is None and endpoint.shell.cron_edit is None and not endpoint.shell.parents
        )

    def assist(self, action: TerminalComplete | TerminalHelp) -> tuple[str, dict[str, object]]:
        endpoint = self._endpoints.get(action.device_id)
        if not endpoint:
            raise ValueError("Open the device first")
        if isinstance(action, TerminalComplete):
            prefix = action.prefix
            matches = []
            if not endpoint.closed and len(prefix) <= 512 and "\n" not in prefix:
                matches = (switch_options(prefix, endpoint.session) if isinstance(endpoint, _IosEndpoint)
                           else shell_options(prefix, endpoint.shell))
                if self._team_enabled(endpoint):
                    team = [cmd for cmd in self.team_commands if cmd.startswith(prefix.lower())]
                    if " " not in prefix:
                        team = sorted({cmd.split()[0] + " " for cmd in team})
                    matches = team + matches
            # Bound replies even when a simulated directory contains many long names.
            candidates = [m for m in matches if len(m.encode()) <= 768][:32]
            return "TerminalCompletion", {"device_id": action.device_id, "candidates": candidates, "prefix": prefix[:512]}
        query = action.token.strip("? ").lower()
        team = [cmd for cmd in self.team_commands if cmd.startswith(query)] if self._team_enabled(endpoint) else []
        if team and query:
            lines = team
        elif isinstance(endpoint, _IosEndpoint):
            lines = resolve_help(action.token.rstrip("?") + "?", endpoint.session.commands(for_help=True))
        else:
            commands = sorted(set(endpoint.shell.commands) | BUILTINS)
            prefix = action.token.strip("? ")
            if prefix == "ip" or prefix.startswith("ip "):
                commands = ["ip addr", "ip link", "ip -br addr", "ip -br link", "ip -s link", "ip route", "ip neigh"]
            elif prefix.startswith("ethtool"):
                commands = [f"ethtool {name}" for name in endpoint.shell.state.interfaces]
            lines = sorted(cmd for cmd in commands if cmd.startswith(prefix))
        return "TerminalHelp", {"device_id": action.device_id, "lines": list(lines) if query else team + list(lines)}

    def handle_input(self, command: TerminalInput) -> BridgeEvent:
        """Execute one input line on the target IOS/Linux session and emit output."""
        endpoint = self._endpoints.get(command.device_id)
        if endpoint is None:
            raise ValueError(f"Unknown terminal device: {command.device_id}")
        words = command.text.lower().split()
        if words and words[0] in ("soc", "op") and self._team_enabled(endpoint):
            output = self.on_team_command(command.device_id, words)
            return self._emit(command.device_id, output, endpoint.prompt, False)
        output, prompt, closed = endpoint.execute(command.text)
        return self._emit(command.device_id, output, prompt, closed)
