"""Read-only completion against the current simulated device."""
from __future__ import annotations

import re
import shlex
from collections.abc import Iterable

from patchpanel.cli.ios.parser import complete_line, resolve_help
from patchpanel.cli.ios.session import IosSession
from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.cli.linux.state import Directory

BUILTINS = {"help", "env", "export", "exit", "history", "whoami", "unset", "printenv", "crontab"}
FILES = {"ls", "cd", "cat", "grep", "chmod", "head", "tail", "wc", "sort", "uniq", "less", "stat"}
# Match one shell token including escaped spaces. Never query the host filesystem.
_LAST = re.compile(r"""(?:\\.|[^\s\\|;>&])+$""")


def switch_options(line: str, session: IosSession) -> list[str]:
    commands = tuple(session.commands(for_help=True))
    ports = [p.id for p in session.switch.device.interfaces] if session.switch else []
    result = complete_line(line, commands, ports)
    if result != line:
        return [result]
    partial = line.split()[-1] if line and not line[-1].isspace() else ""
    base = line.removesuffix(partial)
    try:
        options = resolve_help(line + "?", commands)
        previous = resolve_help(base + "?", commands)
    except ValueError:
        return []
    port_names = {name.casefold(): name for name in ports}
    matches = [base + port_names.get(word, word) + " " for word in options if not word.startswith("<")]
    if "<interface>" in previous:
        matches.extend(base + name + " " for name in ports if name.lower().startswith(partial.lower()))
    return sorted(set(matches))


def _paths(shell: LinuxShell, partial: str, directories: bool) -> list[str]:
    if partial == "~":
        return ["~/"]
    folder, slash, stem = partial.replace("\\ ", " ").rpartition("/")
    try:
        parent = shell.state.lookup(folder + slash if slash else ".")
    except OSError:
        return []
    if not isinstance(parent, Directory) or (shell.state.user != "root" and not parent.mode & 0o004):
        return []
    matches = []
    for name, child in parent.entries.items():
        if not name.startswith(stem) or (name.startswith(".") and not stem.startswith(".")):
            continue
        if directories and not isinstance(child, Directory):
            continue
        path = folder + slash + name + ("/" if isinstance(child, Directory) else "")
        if path.isprintable():
            matches.append(re.sub(r"""([\\\s'"|;>&$])""", r"\\\1", path))
    return matches


def shell_options(line: str, shell: LinuxShell) -> list[str]:
    if shell.login is not None or shell.cron_edit is not None:
        return []
    segment = re.split(r"(?<!\\)(?:\||;|&&)", line)[-1]
    match = _LAST.search(segment)
    partial = match.group() if match else ""
    base = line.removesuffix(partial)
    try:
        words = shlex.split(segment.removesuffix(partial))
    except ValueError:
        return []
    if words and words[0] == "sudo":
        words.pop(0)
    options: Iterable[str] = ()
    if partial.startswith("$"):
        options = ("$" + k for k in shell.state.env)
    elif not words:
        options = set(shell.commands) | BUILTINS
    elif words[-1] in (">", ">>") or words[0] in FILES:
        return sorted(base + path for path in _paths(shell, partial, words[0] == "cd"))
    elif words[0] == "systemctl":
        options = ("status", "restart", "start", "stop") if len(words) == 1 else shell.state.services
    elif words[0] == "journalctl":
        options = shell.state.services if words[-1] in ("-u", "--unit") else ("-u", "-n", "--unit", "--lines", "--no-pager")
    elif words[0] == "ip":
        if len(words) == 1:
            options = ("link", "addr", "route", "neigh", "-br", "-s")
        elif words[-1] in ("-br", "-s"):
            options = ("link", "addr") if words[-1] == "-br" else ("link",)
        elif words[-1] == "dev":
            options = shell.state.interfaces
        elif words[-1] in ("link", "addr", "route", "neigh"):
            options = ("show",)
    elif words[0] == "ethtool":
        options = shell.state.interfaces
    elif words[0] in ("unset", "export"):
        options = shell.state.env
    return sorted(base + word for word in options if word.startswith(partial))
