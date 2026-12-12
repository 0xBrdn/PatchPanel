from collections.abc import Callable
from dataclasses import dataclass

from patchpanel.bridge.schema import Event as BridgeEvent, TerminalInput
from patchpanel.bridge.snapshot import SCHEMA_VERSION
from os.path import commonprefix

from patchpanel.bridge.schema import TerminalComplete, TerminalHelp
from patchpanel.cli.ios.parser import complete_line, format_command_error, IncompleteCommand, InvalidInput, resolve_help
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

    def register_ios(self, device_id: str, session: IosSession) -> None:
        self._endpoints[device_id] = _IosEndpoint(session)

    def register_linux(self, device_id: str, shell: LinuxShell) -> None:
        self._endpoints[device_id] = _LinuxEndpoint(shell)

    def is_open(self, device_id: str) -> bool:
        endpoint = self._endpoints.get(device_id)
        return endpoint is not None and not endpoint.closed

    def has_session(self, device_id: str) -> bool:
        return device_id in self._endpoints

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

    def assist(self, action: TerminalComplete | TerminalHelp) -> tuple[str, dict[str, object]]:
        endpoint = self._endpoints.get(action.device_id)
        if not endpoint:
            raise ValueError("Open the device first")
        if isinstance(endpoint, _LinuxEndpoint):
            builtins = {"help", "env", "export", "exit", "history", "whoami", "unset"}
            commands = sorted(set(endpoint.shell.commands) | builtins)
        if isinstance(action, TerminalComplete):
            if isinstance(endpoint, _IosEndpoint):
                result = complete_line(action.prefix, endpoint.session.commands(for_help=True),
                                       [p.id for p in endpoint.session.switch.device.interfaces] if endpoint.session.switch else [])
            else:
                prefix = action.prefix
                if prefix.startswith(("ip ", "ethtool ")):
                    names = endpoint.shell.state.interfaces
                    commands = [f"ethtool {name}" for name in names] + [
                        f"ip {sub}" for sub in ("link", "addr", "route", "neigh", "-br addr", "-br link", "-s link")
                    ]
                matches = [cmd for cmd in commands if cmd.startswith(prefix)]
                result = commonprefix(matches)
                if len(matches) > 1 and result == prefix:
                    return "TerminalCompletion", {"device_id": action.device_id, "candidates": matches}
            return "TerminalCompletion", {"device_id": action.device_id, "candidates": [result] if result else []}
        if isinstance(endpoint, _IosEndpoint):
            lines = resolve_help(action.token.rstrip("?") + "?", endpoint.session.commands(for_help=True))
        else:
            prefix = action.token.strip("? ")
            if prefix == "ip" or prefix.startswith("ip "):
                commands = ["ip addr", "ip link", "ip -br addr", "ip -br link", "ip -s link", "ip route", "ip neigh"]
            elif prefix.startswith("ethtool"):
                commands = [f"ethtool {name}" for name in endpoint.shell.state.interfaces]
            lines = sorted(cmd for cmd in commands if cmd.startswith(prefix))
        return "TerminalHelp", {"device_id": action.device_id, "lines": list(lines)}

    def handle_input(self, command: TerminalInput) -> BridgeEvent:
        """Execute one input line on the target IOS/Linux session and emit output."""
        endpoint = self._endpoints.get(command.device_id)
        if endpoint is None:
            raise ValueError(f"Unknown terminal device: {command.device_id}")
        output, prompt, closed = endpoint.execute(command.text)
        return self._emit(command.device_id, output, prompt, closed)
