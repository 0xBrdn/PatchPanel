"""Small shell utilities that read only the exercise's virtual machine."""
from datetime import timedelta

from patchpanel.cli.linux.parser import Command, CommandResult
from patchpanel.cli.linux.state import File, ShellState


def _error(text: str) -> CommandResult:
    return CommandResult(stderr=text + "\n", exit_code=1)


def machine(state: ShellState, cmd: Command, stdin: str) -> CommandResult:
    args = cmd.args
    name = cmd.name
    if name == "hostname":
        if args == ("-I",):
            value = " ".join(str(nic.address) for nic, _ in state.interfaces.values() if nic.address)
        elif args in ((), ("-s",)):
            value = state.hostname.split(".")[0] if args else state.hostname
        else:
            return _error("usage: hostname [-s|-I]")
    elif name == "uname":
        fields = {"-s": "Linux", "-n": state.hostname, "-r": "6.6-pp-sim", "-m": "x86_64"}
        flag = args[0] if args else "-s"
        if len(args) > 1 or flag not in (*fields, "-a"):
            return _error("usage: uname [-a|-s|-n|-r|-m]")
        value = " ".join(fields.values()) if flag == "-a" else fields[flag]
    elif name == "uptime":
        value = f"up {timedelta(seconds=int(state.cron.clock.sim_time))}, 1 user"
    elif name == "printenv":
        if not args:
            value = "\n".join(f"{key}={val}" for key, val in sorted(state.env.items()))
        else:
            return CommandResult("".join(state.env[k] + "\n" for k in args if k in state.env),
                                 exit_code=int(any(k not in state.env for k in args)))
    elif name == "id":
        uid = 0 if state.user == "root" else 1000
        value = {"-u": str(uid), "-un": state.user, "-g": str(uid)}.get(
            args[0] if args else "", f"uid={uid}({state.user}) gid={uid}({state.user})")
    elif name == "ethtool":
        if len(args) != 1 or args[0] not in state.interfaces:
            return _error("ethtool: specify an existing interface")
        interface = state.interfaces[args[0]][0].interface
        up = interface.admin_up and interface.link_up
        speed = f"{interface.speed_mbps}Mb/s" if up else "Unknown!"
        value = f"Settings for {interface.id}:\n    Speed: {speed}\n    Link detected: {'yes' if up else 'no'}"
    else:
        return CommandResult(exit_code=int(name == "false"))
    return CommandResult(value + "\n")


def filter_text(state: ShellState, cmd: Command, stdin: str) -> CommandResult:
    args = list(cmd.args)
    name = cmd.name
    count, option = 10, ""
    if args and args[0].startswith("-") and args[0] != "-":
        option = args.pop(0)
        if name in {"head", "tail"}:
            n = args.pop(0) if option == "-n" and args else option.removeprefix("-")
            if not n.isascii() or not n.isdigit() or len(n) > 8:
                return _error(f"{name}: invalid line count")
            count = int(n)
        elif option not in {"wc": ("-l", "-w", "-c"), "sort": ("-r", "-u"), "uniq": ("-c",)}[name]:
            return _error(f"{name}: unsupported option {option}")
    if len(args) > 1:
        return _error(f"usage: {name} [option] [file]")
    data = stdin
    if args and args[0] != "-":
        try:
            file = state.lookup(args[0])
        except OSError as error:
            return _error(f"{name}: {error}")
        if not isinstance(file, File):
            return _error(f"{name}: {args[0]}: Is a directory")
        data = file.content
    lines = data.splitlines(keepends=True)
    if name == "wc":
        counts = {"-l": data.count("\n"), "-w": len(data.split()), "-c": len(data.encode())}
        result = str(counts[option]) if option else " ".join(map(str, counts.values()))
        return CommandResult(result + (" " + args[0] if args else "") + "\n")
    if name == "head":
        return CommandResult("".join(lines[:count]))
    if name == "tail":
        return CommandResult("".join(lines[-count:]) if count else "")
    if name == "sort":
        items = data.splitlines()
        return CommandResult("".join(row + "\n" for row in sorted(set(items) if option == "-u" else items,
                                                                  reverse=option == "-r")))
    groups = []
    for row in data.splitlines():
        if groups and groups[-1][0] == row:
            groups[-1][1] += 1
        else:
            groups.append([row, 1])
    return CommandResult("".join((f"{n:7d} " if option == "-c" else "") + row + "\n" for row, n in groups))


COMMANDS = {**dict.fromkeys(("hostname", "uname", "uptime", "id", "printenv", "ethtool", "true", "false"), machine),
            **dict.fromkeys(("head", "tail", "sort", "uniq", "wc"), filter_text)}
