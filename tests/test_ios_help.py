import pytest

from patchpanel.cli.ios.parser import InvalidInput, resolve_help

pytestmark = pytest.mark.v1


COMMANDS = ("show ip interface", "show ip interface brief", "show interfaces status", "shutdown")


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("?", ("show", "shutdown")),
        ("  Sh?", ("show", "shutdown")),
        ("show?", ("show",)),
        ("show ?", ("interfaces", "ip")),
        ("SHOW\tip\tint?", ("interface",)),
        ("show ip int ?", ("brief", "<cr>")),
        ("show ip int br ?", ("<cr>",)),
        ("show zz?", ()),
    ],
)
def test_help_distinguishes_partial_keywords_from_completed_tokens(
    line: str, expected: tuple[str, ...]
) -> None:
    assert resolve_help(line, iter(COMMANDS)) == expected


def test_help_rejects_ambiguous_or_invalid_context() -> None:
    with pytest.raises(ValueError, match="Ambiguous keyword sh"):
        resolve_help("sh ?", COMMANDS)
    with pytest.raises(InvalidInput):
        resolve_help("show missing ?", COMMANDS)
