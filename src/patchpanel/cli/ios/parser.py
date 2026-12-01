from collections.abc import Iterable


def tokenize(line: str) -> tuple[str, ...]:
    return tuple(line.split())


def match_command(line: str, commands: Iterable[str]) -> tuple[str, ...]:
    """Resolve each keyword against the commands available in the current mode."""
    candidates = [tokenize(command.lower()) for command in commands]
    resolved: list[str] = []
    for index, token in enumerate(tokenize(line.lower())):
        keywords = {command[index] for command in candidates if len(command) > index}
        if token not in keywords:
            matches = sorted(word for word in keywords if word.startswith(token))
            if not matches:
                raise ValueError(f"Unknown keyword: {token}")
            if len(matches) > 1:
                raise ValueError(f"Ambiguous keyword {token}: {', '.join(matches)}")
            token = matches[0]
        resolved.append(token)
        candidates = [cmd for cmd in candidates if len(cmd) > index and cmd[index] == token]

    command = tuple(resolved)
    if not command or command not in candidates:
        raise ValueError("Incomplete command")
    return command
