from collections.abc import Iterator
from random import Random

from patchpanel.cli.ios.parser import match_command
from patchpanel.cli.linux.parser import parse_pipeline
from patchpanel.core.gadgets.payload import PayloadSyntaxError, parse_payload


def mutations(seed: int, samples: tuple[str, ...]) -> Iterator[str]:
    rng = Random(seed)
    alphabet = "abcXYZ019-_$&;|><{}'\"\\? \t\nλ"
    yield from samples
    for _ in range(500):
        value = rng.choice(samples)
        for _ in range(rng.randint(1, 5)):
            start = rng.randrange(len(value) + 1)
            end = min(len(value), start + rng.randrange(4))
            value = value[:start] + rng.choice(alphabet) + value[end:]
        yield value


def test_ios_keyword_mutations() -> None:
    commands = ("show version", "show interfaces", "interface <name>", "show vlan")
    for line in mutations(11, ("sh ver", "interface Gi0/2", "show interfaces", "")):
        try:
            words = match_command(line, commands)
        except ValueError:
            continue
        assert words in (("show", "version"), ("show", "interfaces"), ("show", "vlan")) or (
            len(words) == 2 and words[0] == "interface" and words[1] in line.split()
        )


def test_shell_pipeline_mutations() -> None:
    for line in mutations(12, ("echo 'two words' | cat", 'echo "$HOME"', "pwd", "")):
        try:
            pipeline = parse_pipeline(line)
        except ValueError:
            continue
        assert all(isinstance(word, str) for command in pipeline for word in (command.name, *command.args))
        assert len(pipeline) <= line.count("|") + 1


def test_payload_summary_mutations() -> None:
    for source in mutations(13, ("STRING demo\nENTER", "DELAY 12\nGUI r", "")):
        try:
            result = parse_payload(source)
        except PayloadSyntaxError:
            continue
        assert result.instructions == sum(bool(line.lstrip(" \t")) for line in source.splitlines())
        assert result.delay_ms >= 0
        assert 0 <= result.text_characters <= len(source)
