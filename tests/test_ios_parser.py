import pytest

from patchpanel.cli.ios.parser import match_command, tokenize

pytestmark = pytest.mark.v1


COMMANDS = ("show ip interface", "show ip interface brief", "show interfaces status", "shutdown")


def test_tokenizer_preserves_spelling_and_splits_whitespace() -> None:
    assert tokenize("  interface\tGi0/1  ") == ("interface", "Gi0/1")


def test_abbreviations_resolve_in_the_current_command_set() -> None:
    assert match_command("  SH ip\tint br ", COMMANDS[:-1]) == ("show", "ip", "interface", "brief")


def test_later_tokens_cannot_disambiguate_an_earlier_keyword() -> None:
    with pytest.raises(ValueError, match="Ambiguous keyword sh: show, shutdown"):
        match_command("sh ip int br", COMMANDS)


def test_exact_keyword_wins_over_a_longer_prefix_match() -> None:
    assert match_command("show ip", ["show ip", "show ipv6"]) == ("show", "ip")


def test_complete_command_can_also_have_subcommands() -> None:
    assert match_command("show ip int", COMMANDS) == ("show", "ip", "interface")


@pytest.mark.parametrize("line", ["", "show ip"])
def test_incomplete_command_is_rejected(line: str) -> None:
    with pytest.raises(ValueError, match="Incomplete command"):
        match_command(line, COMMANDS)


@pytest.mark.parametrize("line", ["show missing", "shutdown extra"])
def test_unknown_keyword_is_rejected(line: str) -> None:
    with pytest.raises(ValueError, match="Unknown keyword"):
        match_command(line, COMMANDS)
