import pytest

from patchpanel.cli.ios.parser import complete_line

pytestmark = pytest.mark.v1


COMMANDS = ("show ip interface", "show ip interface brief", "shutdown", "interface <interface>")
PORTS = ("GigabitEthernet0/1", "GigabitEthernet0/10", "Loopback0")


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("  sho", "  show "),
        ("sh", "sh"),
        ("sho\tip int", "sho\tip interface "),
        ("show ip interface ", "show ip interface brief "),
        ("show missing ", "show missing "),
        ("int lo", "int Loopback0 "),
        ("int gi", "int gi"),
        ("int Gi0/1", "int GigabitEthernet0/1 "),
        ("interface gigabitethernet0/1", "interface GigabitEthernet0/1 "),
        ("show lo", "show lo"),
        ("int unknown", "int unknown"),
    ],
)
def test_tab_completes_only_unambiguous_tokens(line: str, expected: str) -> None:
    assert complete_line(line, iter(COMMANDS), iter(PORTS)) == expected


def test_interface_completion_preserves_subcommand_context() -> None:
    commands = ["show interfaces <interface> status"]
    assert complete_line("show int Loopback0 st", commands, PORTS) == "show int Loopback0 status "


def test_empty_interface_inventory_keeps_the_command_keyword_available() -> None:
    assert complete_line("int", COMMANDS) == "interface "
    assert complete_line("interface ", COMMANDS) == "interface "
