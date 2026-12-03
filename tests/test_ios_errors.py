import pytest

from patchpanel.cli.ios.parser import IncompleteCommand, InvalidInput, format_command_error, match_command

pytestmark = pytest.mark.v1


@pytest.mark.parametrize(
    ("line", "prompt", "column"),
    [
        ("bad", "", 0),
        ("  sh  ix", "R1#", 10),
        ("SH\tIP\tINTX", "R1#", 19),
        ("show ip interface extra", "", 18),
    ],
)
def test_invalid_input_points_to_first_unmatched_character(line: str, prompt: str, column: int) -> None:
    with pytest.raises(InvalidInput) as caught:
        match_command(line, ["show ip interface"])
    marker, message = format_command_error(caught.value, line, prompt).splitlines()
    assert marker == " " * column + "^"
    assert message == "% Invalid input detected at '^' marker."


@pytest.mark.parametrize("line", ["", "sh ip  "])
def test_incomplete_command_has_no_caret(line: str) -> None:
    with pytest.raises(IncompleteCommand) as caught:
        match_command(line, ["show ip interface"])
    assert format_command_error(caught.value, line, "Switch#") == "% Incomplete command."
