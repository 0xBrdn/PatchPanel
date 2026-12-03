from shlex import quote

from patchpanel.cli.linux.parser import Command, CommandResult
from patchpanel.cli.linux.state import ShellState
from patchpanel.packets.display import compile_filter, frame_summary


def tcpdump(state: ShellState, command: Command, stdin: str) -> CommandResult:
    if len(command.args) < 2 or command.args[0] != "-i":
        return CommandResult(stderr="tcpdump: expected -i interface [filter]\n", exit_code=1)
    interface = command.args[1]
    capture = state.captures.get(interface)
    if capture is None:
        return CommandResult(stderr=f"tcpdump: unknown interface: {interface}\n", exit_code=1)
    try:
        args = command.args[2:]
        expression = " ".join(
            quote(arg) if i and args[i - 1].lower().split()[-1:] == ["contains"] else arg
            for i, arg in enumerate(args)
        )
        matches = compile_filter(expression)
    except (ValueError, IndexError) as error:
        reason = "incomplete filter" if isinstance(error, IndexError) else str(error)
        return CommandResult(stderr=f"tcpdump: {reason}\n", exit_code=1)
    lines = (frame_summary(entry) for entry in capture.snapshot() if matches(entry))
    return CommandResult("".join(line + "\n" for line in lines))
