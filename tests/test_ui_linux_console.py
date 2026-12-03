import pytest

pygame = pytest.importorskip("pygame")

from patchpanel.core.world import PhysicalDevice
from patchpanel.ui.interaction import nearest_interaction
from patchpanel.ui.linux_console import LinuxConsole
from patchpanel.ui.room_map import TILE, example_map

pytestmark = pytest.mark.v1


@pytest.mark.parametrize("kind", ["server", "workstation", "laptop"])
def test_linux_console_binds_to_the_selected_host(kind):
    pygame.font.init()
    layout = example_map()
    host = layout.world.devices[-1]
    host.kind = kind
    target = nearest_interaction(layout, pygame.Vector2(13.5, 7.5) * TILE)
    assert (target.target_id, target.console) == (host.id, "linux")
    console = LinuxConsole(layout, target.target_id)
    assert "eth0" in console.execute("ip addr")
    assert console.execute("cd /tmp") == ""
    assert console.prompt() == "operator@desk-pc:/tmp$ "
    assert "command not found" in console.execute("missing")
    console.execute("exit")
    assert console.closed

    reopened = LinuxConsole(layout, host.id)
    assert not reopened.closed
    assert reopened.execute("pwd") == "/tmp\n"
    layout.world.devices.append(PhysicalDevice("other", "server", "office"))
    assert LinuxConsole(layout, "other").execute("pwd") == "/home/operator\n"
