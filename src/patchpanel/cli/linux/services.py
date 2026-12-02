from patchpanel.cli.linux.parser import Command, CommandResult
from patchpanel.cli.linux.state import JournalEntry, ShellState, service_unit


def systemctl(state: ShellState, command: Command, stdin: str) -> CommandResult:
    if len(command.args) != 2 or command.args[0] not in ("status", "start", "stop", "restart"):
        return CommandResult(stderr="systemctl: expected status, start, stop, or restart followed by a unit\n", exit_code=1)
    action, name = command.args
    unit = service_unit(name)
    service = state.services.get(unit)
    if service is None:
        return CommandResult(stderr=f"Unit {unit} not found.\n", exit_code=4 if action == "status" else 5)
    if action == "status":
        status = "active (running)" if service.active else "inactive (dead)"
        return CommandResult(f"{unit} - {service.description}\n   Active: {status}\n", exit_code=0 if service.active else 3)
    if action in ("stop", "restart") and service.active:
        service.active = False
        state.journal.append(JournalEntry(unit, f"Stopped {service.description}."))
    if action in ("start", "restart") and not service.active:
        service.active = True
        state.journal.append(JournalEntry(unit, f"Started {service.description}."))
    return CommandResult()


def journalctl(state: ShellState, command: Command, stdin: str) -> CommandResult:
    units = set()
    limit = None
    args = iter(command.args)
    for option in args:
        if option == "--no-pager":
            continue
        if option in ("-u", "--unit"):
            name = next(args, "")
            if not name or name.startswith("-"):
                return CommandResult(stderr="journalctl: expected a unit name\n", exit_code=1)
            units.add(service_unit(name))
        elif option in ("-n", "--lines"):
            count = next(args, "")
            if not count.isascii() or not count.isdecimal():
                return CommandResult(stderr="journalctl: expected a nonnegative line count\n", exit_code=1)
            limit = int(count)
        else:
            return CommandResult(stderr=f"journalctl: unsupported option: {option}\n", exit_code=1)
    entries = [entry for entry in state.journal if not units or entry.unit in units]
    if limit is not None:
        entries = entries[-limit:] if limit else []
    lines = (f"{entry.timestamp.isoformat(timespec='seconds')} {state.hostname} {entry.unit}: {entry.message}\n"
             for entry in entries)
    return CommandResult("".join(lines))
