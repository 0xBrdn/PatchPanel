import pytest

from patchpanel.core.gadgets.payload import PayloadSummary, PayloadSyntaxError, parse_payload


def test_summary_counts_commands_delays_and_literal_text() -> None:
    script = "  DELAY 125\r\n\r\nGUI A\r\nSTRING  Test text  \r\nENTER\t\r\nDELAY\t25"
    assert parse_payload(script) == PayloadSummary(5, 150, len(" Test text  "))


def test_blank_script_and_zero_delay() -> None:
    assert parse_payload("\n \t\n") == PayloadSummary(0, 0, 0)
    assert parse_payload("DELAY 0") == PayloadSummary(1, 0, 0)


@pytest.mark.parametrize("line", [
    "UNKNOWN", "DELAY", "DELAY -1", "DELAY 2.5", "DELAY 1 2",
    "STRING", "GUI", "GUI A B", "ENTER extra",
])
def test_syntax_error_reports_original_line_number(line: str) -> None:
    with pytest.raises(PayloadSyntaxError, match="Line 3") as error:
        parse_payload(f"ENTER\n\n{line}")
    assert error.value.line == 3
