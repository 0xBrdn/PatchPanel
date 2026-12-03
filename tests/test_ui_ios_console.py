import pytest

pygame = pytest.importorskip("pygame")

from patchpanel.ui.ios_console import IosConsole
from patchpanel.ui.room_map import example_map

pytestmark = pytest.mark.v1


def test_console_binds_to_selected_device_and_preserves_configuration():
    pygame.font.init()
    layout = example_map()
    console = IosConsole(layout, "router")
    assert console.complete("ena") == "enable "
    assert "enable" in console.help("")
    assert "Invalid input" in console.execute("invalid")
    for line in ("enable", "configure terminal", "interface Gi0/0", "shutdown", "end"):
        assert console.execute(line) is None
    assert not layout.world.devices[1].interfaces[0].admin_up
    assert layout.world.devices[0].interfaces[0].admin_up
    assert console.execute("copy running-config startup-config") == "[OK]"
    console.execute("exit")
    reopened = IosConsole(layout, "router")
    assert reopened.session.prompt == "router>"
    assert "shutdown" in reopened.session.switch.startup_config
    assert IosConsole(layout, "switch").session.switch.startup_config is None
