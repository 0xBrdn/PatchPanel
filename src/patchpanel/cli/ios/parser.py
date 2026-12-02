import re
from collections.abc import Iterable


class InvalidInput(ValueError):
    def __init__(self, token: str, offset: int) -> None:
        super().__init__(f"Unknown keyword: {token}")
        self.offset = offset


class IncompleteCommand(ValueError):
    def __init__(self) -> None:
        super().__init__("Incomplete command")


def format_command_error(error: InvalidInput | IncompleteCommand, line: str, prompt: str = "") -> str:
    if isinstance(error, IncompleteCommand):
        return "% Incomplete command."
    column = len((prompt + line[:error.offset]).expandtabs())
    return f"{' ' * column}^\n% Invalid input detected at '^' marker."


def tokenize(line: str) -> tuple[str, ...]:
    return tuple(line.split())


def _resolve_prefix(
    line: str, commands: Iterable[str]
) -> tuple[tuple[str, ...], list[tuple[str, ...]]]:
    candidates = [tokenize(command.lower()) for command in commands]
    resolved: list[str] = []
    for index, word in enumerate(re.finditer(r"\S+", line)):
        token = word.group().lower()
        keywords = {command[index] for command in candidates if len(command) > index}
        parameter = next((key for key in keywords if key.startswith("<") and key.endswith(">")), None)
        if parameter is not None and len(keywords) == 1:
            token = parameter
        elif token not in keywords:
            matches = sorted(word for word in keywords if word.startswith(token))
            if not matches and parameter is not None:
                matches = [parameter]
            if not matches:
                offset = word.start()
                for length in range(1, len(token) + 1):
                    if not any(keyword.startswith(token[:length]) for keyword in keywords):
                        break
                    offset += 1
                raise InvalidInput(token, offset)
            if len(matches) > 1:
                raise ValueError(f"Ambiguous keyword {token}: {', '.join(matches)}")
            token = matches[0]
        resolved.append(word.group() if token == parameter else token)
        candidates = [cmd for cmd in candidates if len(cmd) > index and cmd[index] == token]

    return tuple(resolved), candidates


def match_command(line: str, commands: Iterable[str]) -> tuple[str, ...]:
    """Resolve each keyword against the commands available in the current mode."""
    command, candidates = _resolve_prefix(line, commands)
    if not command or not any(len(candidate) == len(command) for candidate in candidates):
        raise IncompleteCommand()
    return command


def _split_partial(text: str) -> tuple[str, str]:
    words = tokenize(text)
    partial = words[-1] if words and not text[-1].isspace() else ""
    return text.removesuffix(partial), partial


def resolve_help(line: str, commands: Iterable[str]) -> tuple[str, ...]:
    """List matching keywords for an IOS input line ending in '?'."""
    if not line.endswith("?"):
        raise ValueError("Help input must end with '?'")
    context, partial = _split_partial(line[:-1])
    resolved, candidates = _resolve_prefix(context, commands)
    index = len(resolved)
    keywords = sorted({
        command[index] for command in candidates
        if len(command) > index and command[index].startswith(partial.lower())
    })
    if not partial and resolved and any(len(candidate) == index for candidate in candidates):
        keywords.append("<cr>")
    return tuple(keywords)


def complete_line(line: str, commands: Iterable[str], interfaces: Iterable[str] = ()) -> str:
    """Complete the final token. Use <interface> in commands that accept a port name."""
    context, partial = _split_partial(line)
    names = {name.lower(): name for name in interfaces}
    expanded: list[str] = []
    for command in commands:
        tokens = tokenize(command)
        if "<interface>" in tokens and names:
            for name in names.values():
                expanded.append(" ".join(name if token == "<interface>" else token for token in tokens))
        else:
            expanded.append(command)

    try:
        choices = resolve_help(context + "?", expanded)
    except ValueError:
        return line
    keyword = partial.lower()
    short_port = re.fullmatch(r"([a-z-]+)([0-9][0-9/.:]*)", keyword)
    matches = {choice for choice in choices if choice not in ("<cr>", "<interface>") and choice.startswith(keyword)}
    if short_port:
        for choice in choices:
            port = re.fullmatch(r"([a-z-]+)([0-9][0-9/.:]*)", choice)
            if choice in names and port and port[1].startswith(short_port[1]) and port[2] == short_port[2]:
                matches.add(choice)
    if keyword in matches:
        selected = keyword
    elif len(matches) == 1:
        selected = matches.pop()
    else:
        return line
    return context + names.get(selected, selected) + " "
