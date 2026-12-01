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


def match_command(line: str, commands: Iterable[str]) -> tuple[str, ...]:
    """Resolve each keyword against the commands available in the current mode."""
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

    command = tuple(resolved)
    if not command or command not in candidates:
        raise IncompleteCommand()
    return command
