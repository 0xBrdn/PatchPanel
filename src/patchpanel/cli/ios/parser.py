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
        if token not in keywords:
            matches = sorted(word for word in keywords if word.startswith(token))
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
        resolved.append(token)
        candidates = [cmd for cmd in candidates if len(cmd) > index and cmd[index] == token]

    return tuple(resolved), candidates


def match_command(line: str, commands: Iterable[str]) -> tuple[str, ...]:
    """Resolve each keyword against the commands available in the current mode."""
    command, candidates = _resolve_prefix(line, commands)
    if not command or command not in candidates:
        raise IncompleteCommand()
    return command


def resolve_help(line: str, commands: Iterable[str]) -> tuple[str, ...]:
    """List matching keywords for an IOS input line ending in '?'."""
    if not line.endswith("?"):
        raise ValueError("Help input must end with '?'")
    text = line[:-1]
    words = tokenize(text)
    partial = words[-1] if words and not text[-1].isspace() else ""
    context = text.removesuffix(partial) if partial else text
    resolved, candidates = _resolve_prefix(context, commands)
    index = len(resolved)
    keywords = sorted({
        command[index] for command in candidates
        if len(command) > index and command[index].startswith(partial.lower())
    })
    if not partial and resolved and resolved in candidates:
        keywords.append("<cr>")
    return tuple(keywords)
