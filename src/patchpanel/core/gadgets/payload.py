import re
from dataclasses import dataclass


@dataclass(frozen=True)
class PayloadSummary:
    instructions: int
    delay_ms: int
    text_characters: int


class PayloadSyntaxError(ValueError):
    def __init__(self, line: int, message: str) -> None:
        self.line = line
        super().__init__(f"Line {line}: {message}")


def parse_payload(source: str) -> PayloadSummary:
    """Check a simulation script and summarize its timing and text volume."""
    instructions = delay_ms = text_characters = 0
    for number, line in enumerate(source.splitlines(), start=1):
        line = line.lstrip(" \t")
        if not line:
            continue
        parts = re.split(r"[ \t]", line, maxsplit=1)
        command = parts[0]
        argument = parts[1] if len(parts) == 2 else ""
        match command:
            case "DELAY":
                value = argument.strip(" \t")
                if not re.fullmatch(r"[0-9]+", value):
                    raise PayloadSyntaxError(number, "DELAY requires a nonnegative millisecond count")
                try:
                    delay_ms += int(value)
                except ValueError as error:
                    raise PayloadSyntaxError(number, "DELAY value is too large") from error
            case "STRING":
                if not argument:
                    raise PayloadSyntaxError(number, "STRING requires text")
                text_characters += len(argument)
            case "GUI":
                if not re.fullmatch(r"[A-Za-z0-9]+", argument.strip(" \t")):
                    raise PayloadSyntaxError(number, "GUI requires one key name")
            case "ENTER":
                if argument.strip(" \t"):
                    raise PayloadSyntaxError(number, "ENTER takes no argument")
            case _:
                raise PayloadSyntaxError(number, f"Unknown instruction {command!r}")
        instructions += 1
    return PayloadSummary(instructions, delay_ms, text_characters)
