import pytest

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.prompt import render_prompt

pytestmark = pytest.mark.v1


@pytest.mark.parametrize(
    ("hostname", "mode", "expected"),
    [
        ("Switch", IosMode.USER, "Switch>"),
        ("Switch", IosMode.PRIV, "Switch#"),
        ("Core-01", IosMode.CONFIG, "Core-01(config)#"),
        ("Switch", IosMode.CONFIG_IF, "Switch(config-if)#"),
        ("Access-02", IosMode.CONFIG_VLAN, "Access-02(config-vlan)#"),
        ("Router", IosMode.CONFIG_ROUTER, "Router(config-router)#"),
    ],
)
def test_prompt_reflects_hostname_and_mode(hostname: str, mode: IosMode, expected: str) -> None:
    assert render_prompt(hostname, mode) == expected
