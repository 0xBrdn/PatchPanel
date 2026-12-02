import re
from collections.abc import Iterator
from stat import S_IFDIR, S_IFREG, filemode

from patchpanel.cli.linux.parser import Command, CommandResult
from patchpanel.cli.linux.state import Directory, File, ShellState


def _options(args: tuple[str, ...], allowed: str) -> tuple[set[str], list[str]]:
    flags: set[str] = set()
    for index, arg in enumerate(args):
        if arg == "--":
            return flags, list(args[index + 1:])
        if not arg.startswith("-") or arg == "-":
            return flags, list(args[index:])
        for flag in arg[1:]:
            if flag not in allowed:
                raise ValueError(f"invalid option: {arg}")
            flags.add(flag)
    return flags, []


def _error(command: Command, message: str, code: int = 1) -> CommandResult:
    return CommandResult(stderr=f"{command.name}: {message}\n", exit_code=code)


def _path_error(error: OSError) -> str:
    reason = "not a directory" if isinstance(error, NotADirectoryError) else "no such file or directory"
    return f"{error.args[0]}: {reason}"


def pwd(state: ShellState, command: Command, stdin: str) -> CommandResult:
    if command.args:
        return _error(command, "unexpected argument")
    return CommandResult(state.cwd + "\n")


def cd(state: ShellState, command: Command, stdin: str) -> CommandResult:
    args = command.args
    if args[:1] == ("--",):
        args = args[1:]
    if len(args) > 1:
        return _error(command, "too many arguments")
    previous = args == ("-",)
    if not args or previous:
        key = "OLDPWD" if previous else "HOME"
        if key not in state.env:
            return _error(command, f"{key} not set")
        path = state.env[key]
    else:
        path = args[0]
    try:
        state.change_directory(path)
    except OSError as error:
        return _error(command, _path_error(error))
    return CommandResult(state.cwd + "\n" if previous else "")


def echo(state: ShellState, command: Command, stdin: str) -> CommandResult:
    args = command.args
    suppress_newline = args[:1] == ("-n",)
    text = " ".join(args[1:] if suppress_newline else args)
    return CommandResult(text if suppress_newline else text + "\n")


def ls(state: ShellState, command: Command, stdin: str) -> CommandResult:
    try:
        flags, paths = _options(command.args, "al")
    except ValueError as error:
        return _error(command, str(error), 2)
    output, errors = [], []
    for path in paths or ["."]:
        try:
            node = state.lookup(path)
            if isinstance(node, Directory):
                entries = dict(node.entries)
                if "a" in flags:
                    entries.update({".": node, "..": state.lookup(path + "/..")})
                else:
                    entries = {name: item for name, item in entries.items() if not name.startswith(".")}
                if len(paths) > 1:
                    output.append(f"{path}:\n")
            else:
                entries = {path: node}
            for name, item in sorted(entries.items()):
                kind = S_IFDIR if isinstance(item, Directory) else S_IFREG
                prefix = filemode(kind | item.mode) + " " if "l" in flags else ""
                output.append(f"{prefix}{name}\n")
        except OSError as error:
            errors.append(f"ls: {_path_error(error)}\n")
    return CommandResult("".join(output), "".join(errors), 2 if errors else 0)


def _inputs(state: ShellState, paths: list[str], stdin: str) -> Iterator[tuple[str, str, str]]:
    for path in paths or ["-"]:
        if path == "-":
            yield "(standard input)", stdin, ""
            stdin = ""
            continue
        try:
            node = state.lookup(path)
        except OSError as error:
            yield path, "", _path_error(error)
            continue
        if isinstance(node, File):
            yield path, node.content, ""
        else:
            yield path, "", f"{path}: is a directory"


def cat(state: ShellState, command: Command, stdin: str) -> CommandResult:
    try:
        _, paths = _options(command.args, "")
    except ValueError as error:
        return _error(command, str(error))
    output, errors = [], []
    for _, content, error in _inputs(state, paths, stdin):
        output.append(content)
        if error:
            errors.append(f"cat: {error}\n")
    return CommandResult("".join(output), "".join(errors), int(bool(errors)))


def grep(state: ShellState, command: Command, stdin: str) -> CommandResult:
    try:
        flags, args = _options(command.args, "invF")
        if not args:
            return _error(command, "missing pattern", 2)
        pattern = re.compile(re.escape(args[0]) if "F" in flags else args[0], re.I if "i" in flags else 0)
    except (ValueError, re.error) as error:
        return _error(command, str(error), 2)
    output, errors = [], []
    paths = args[1:]
    for path, content, error in _inputs(state, paths, stdin):
        if error:
            errors.append(f"grep: {error}\n")
            continue
        lines = content.split("\n")
        if lines[-1] == "":
            lines.pop()
        for number, line in enumerate(lines, 1):
            if bool(pattern.search(line)) != ("v" in flags):
                prefix = path + ":" if len(paths) > 1 else ""
                if "n" in flags:
                    prefix += f"{number}:"
                output.append(f"{prefix}{line}\n")
    return CommandResult("".join(output), "".join(errors), 2 if errors else int(not output))


def chmod(state: ShellState, command: Command, stdin: str) -> CommandResult:
    args = command.args[1:] if command.args[:1] == ("--",) else command.args
    if len(args) < 2:
        return _error(command, "expected a mode and at least one path")
    mode, *paths = args
    numeric = re.fullmatch(r"[0-7]{1,4}", mode)
    symbolic = re.fullmatch(r"([ugoa]*)([+=-])([rwx]*)", mode)
    if not numeric and not symbolic:
        return _error(command, f"invalid mode: {mode}")
    errors = []
    for path in paths:
        try:
            node = state.lookup(path)
        except OSError as error:
            errors.append(f"chmod: {_path_error(error)}\n")
            continue
        if numeric:
            node.mode = int(mode, 8)
        else:
            who, operator, permissions = symbolic.groups()
            bits = sum(bit for letter, bit in (("r", 4), ("w", 2), ("x", 1)) if letter in permissions)
            for group, shift in (("u", 6), ("g", 3), ("o", 0)):
                if not who or "a" in who or group in who:
                    if operator == "=":
                        node.mode &= ~(7 << shift)
                    if operator == "-":
                        node.mode &= ~(bits << shift)
                    else:
                        node.mode |= bits << shift
    return CommandResult(stderr="".join(errors), exit_code=int(bool(errors)))


COMMANDS = {"ls": ls, "cd": cd, "pwd": pwd, "cat": cat, "grep": grep, "echo": echo, "chmod": chmod}
