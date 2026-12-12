from pathlib import Path

from patchpanel.bridge.gameplay import Gameplay
from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.session import IosSession
from patchpanel.cli.linux.parser import LinuxShell
from patchpanel.core.cabling import EthernetCable, PortRef
from patchpanel.core.mission_monitor import Outcome


def test_service_ticket_replay_requires_the_terminal_session() -> None:
    scenario = next((Path(__file__).resolve().parents[1] / "scenarios/skirmish").glob("07-*.yaml"))
    game = Gameplay(scenario, "Red")
    layout, mission = game.services, game.monitor
    shell = LinuxShell(layout.linux_hosts["review-terminal"])
    assert shell.execute("kerberoast").exit_code == 1
    player = layout.world.actors[0]
    cabling = layout.world.cabling
    assert player.move_through(layout.world.doors[0], (17, 8), cabling.events)
    cable = next(item for item in player.inventory if isinstance(item, EthernetCable))
    for endpoint in ("review-terminal", "replay-station"):
        cabling.plug(cable, PortRef(endpoint, "eth0"))
    assert "svc-print" in shell.execute("journalctl -u directory-replay").stdout
    assert mission.advance(50) == Outcome.RUNNING
    assert shell.execute("kerberoast").exit_code == 0
    assert mission.advance(50) == Outcome.WON


def test_guest_port_requires_bidirectional_monitoring_and_inspection() -> None:
    scenario = next((Path(__file__).resolve().parents[1] / "scenarios/skirmish").glob("08-*.yaml"))
    game = Gameplay(scenario, "Blue")
    layout, mission = game.services, game.monitor
    console = IosSession("SW-B", IosMode.CONFIG, layout.ios_devices["SW-B"])
    console.execute("ip arp inspection vlan 1")
    console.execute("monitor session 1 source interface Gi0/2 rx")
    console.execute("monitor session 1 destination interface Gi0/1")
    assert mission.advance(50) == Outcome.RUNNING
    assert mission.results["Inspect guest ARP"]
    console.execute("monitor session 1 source interface Gi0/2 both")
    console.execute("interface Gi0/2")
    console.execute("ip arp inspection trust")
    assert mission.advance(50) == Outcome.RUNNING
    assert mission.results["Mirror guest traffic"]
    console.execute("no ip arp inspection trust")
    assert mission.advance(50) == Outcome.WON
