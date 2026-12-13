"""Play the tower assignments through the same movement, lift and shell APIs as Godot."""
import json
from itertools import pairwise
from pathlib import Path

import pytest

from patchpanel.bridge.commands import CommandDispatcher
from patchpanel.bridge.gameplay import Gameplay
from patchpanel.bridge.schema import (
    Command,
    GameAction,
    MoveIntent,
    OpenDevice,
    TerminalComplete,
    TerminalHelp,
    TerminalInput,
)
from patchpanel.bridge.session import BridgeSession
from patchpanel.bridge.validation import encode_message
from patchpanel.core.events import PortRef
from patchpanel.core.mission_monitor import Outcome
from patchpanel.core.spatial.noise import MovementMode

ROOT = Path(__file__).resolve().parents[1]
OPERATIONS = ROOT / "scenarios/operations"


def play(code: str) -> Gameplay:
    return Gameplay(next(OPERATIONS.glob(code + "-*.yaml")))


def move(game: Gameplay, x: int, y: int) -> None:
    dispatch = CommandDispatcher(game.world, grids=game.grids)
    player = game.monitor.operation.player
    for axis, dest in enumerate((x, y)):
        while player.position[axis] != dest:
            step = 1. if player.position[axis] < dest else -1.
            direction = (0., step) if axis else (step, 0.)
            assert dispatch.dispatch(Command(1, 0, MoveIntent(direction)))
            game.advance(.14)


def visit(game: Gameplay, host: str) -> None:
    op = game.monitor.operation
    room = op.stations[host].room_id
    if op.player.room_id != room:
        move(game, 11, 6)
        game.game_action(GameAction("take_lift", room))
        assert op.player.in_transit
        game.advance(3)
        assert not op.player.in_transit and op.player.room_id == room
    x, y = game.layout.host_tiles[host]
    move(game, x + (1 if x < 11 else -1), y)
    dispatch = CommandDispatcher(game.world, on_open_device=game.open_device)
    assert dispatch.dispatch(Command(1, 1, OpenDevice(host)))


def execute(game: Gameplay, host: str, text: str) -> str:
    out = game.terminal.handle_input(TerminalInput(host, text)).fields
    assert not out["closed"] and out["prompt"]
    return out["output"]


@pytest.mark.parametrize("path", sorted(OPERATIONS.glob("*.yaml")), ids=lambda path: path.stem)
def test_complete_operation(path: Path):
    team = "Blue" if path.name.startswith("b") else "Red"
    with pytest.raises(ValueError, match=team):
        Gameplay(path, "Blue" if team == "Red" else "Red")
    game = Gameplay(path, team)
    op = game.monitor.operation
    if path.stem.startswith("r06"):
        game.game_action(GameAction("select_kit", "scout"))
    for task in op.tasks:
        host = task.host
        visit(game, host)
        if op.blue:
            assert task.evidence in execute(game, host, f"soc inspect {host}")
            if task.action == "dismiss":
                execute(game, host, f"soc dismiss {host}")
            else:
                execute(game, host, f"soc isolate {host}")
                assert not op.online(host)
                execute(game, host, f"soc {task.action} {host}")
                assert "progress" in execute(game, host, f"soc release {host}")
                game.advance(6)
                execute(game, host, f"soc release {host}")
                assert op.online(host)
                execute(game, host, f"soc resolve {host}")
        else:
            if game.monitor.detection.level >= 30 and op.charges:
                assert "charge spent" in execute(game, host, "op boost")
            assert "confirmed" in execute(game, host, f"op {task.action}")
        assert task.id in op.done
        encode_message(BridgeSession(game.world, gameplay=game)._snapshot(0))
    result = game.mission_entity().fields
    assert result["outcome"] == "Won"
    assert 0 < sum(result["operation"]["score"].values()) <= 100


def test_response_has_physical_costs_and_remote_console_cannot_repair():
    game = play("b03")
    op = game.monitor.operation
    visit(game, "desk-pc")
    execute(game, "desk-pc", "soc inspect dispatch")
    execute(game, "desk-pc", "soc isolate dispatch")
    assert "Local" in execute(game, "desk-pc", "soc restore dispatch")
    assert "Wrong team" in execute(game, "desk-pc", "op heat")
    game.advance(55)
    assert op.tickets["desk-pc"].failed and not op.tickets["dispatch"].failed
    assert op.uptime < 100
    for host in op.stations:
        game.world.cabling.set_interface_admin_up(PortRef(host, "eth0"), False)
    game.advance(15)
    assert game.monitor.outcome == Outcome.OUTAGE
    assert "closed" in execute(game, "desk-pc", "soc inspect desk-pc")


def test_false_positive_release_and_recovery():
    game = play("b02")
    visit(game, "weather")
    for action in ("inspect", "isolate", "release", "dismiss"):
        execute(game, "weather", f"soc {action} weather")
    assert game.monitor.alert_fatigue == 1
    assert game.monitor.operation.online("weather")
    assert game.monitor.results["Review report / weather"]


def test_discovery_kit_access_and_completion():
    game = play("r01")
    op = game.monitor.operation
    game.game_action(GameAction("select_kit", "courier"))
    visit(game, "desk-pc")
    assert "dispatch" not in execute(game, "desk-pc", "op map")
    assert "Next checkpoint" in execute(game, "desk-pc", "op extract")
    assert "Wrong team" in execute(game, "desk-pc", "soc isolate desk-pc")
    assert game.terminal.assist(TerminalComplete("desk-pc", "op co"))[1]["candidates"] == ["op collect"]
    assert "op stamp" in game.terminal.assist(TerminalHelp("desk-pc", "op"))[1]["lines"]
    visit(game, "weather")
    assert "Return" in execute(game, "desk-pc", "op extract")
    assert "dispatch" in execute(game, "weather", "op map")
    assert "collected" in execute(game, "weather", "op stamp")
    assert op.charges == 2
    with pytest.raises(ValueError):
        game.game_action(GameAction("select_kit", "scout"))
    for action in ("lock_account", "isolate_host"):
        with pytest.raises(ValueError, match="Blue"):
            game.game_action(GameAction(action, "desk-pc"))


def test_suspicion_limits_and_timer():
    game = play("r03")
    dispatch = CommandDispatcher(game.world, grids=game.grids)
    for i in range(34):
        assert dispatch.dispatch(Command(1, i, MoveIntent((1. if i % 2 == 0 else -1., 0.), MovementMode.RUN)))
    game.advance(.05)
    assert game.monitor.outcome == Outcome.EXPOSED
    game = play("r02")
    game.monitor.detection.add_noise(100)
    game.advance(.05)
    assert game.monitor.outcome == Outcome.DETECTED
    game = play("b01")
    game.monitor.advance(300000)
    assert game.monitor.outcome == Outcome.TIMED_OUT


def test_pack_has_two_independent_routes_and_original_nodes():
    pack = json.loads((ROOT / "client/menu/campaign_pack.json").read_text())
    nodes = pack["nodes"]
    assert len({n["id"] for n in nodes}) == len(nodes) == 28
    for track in ("Sentinel", "Phantom"):
        route = [n for n in nodes if n.get("track") == track]
        assert len(route) == 6 and route[0]["requires"] == []
        for before, after in pairwise(route):
            assert after["requires"] == [before["id"]]
    for node in nodes:
        game = Gameplay(ROOT / node["scenario"], node["role"])
        assert node["duration_seconds"] * 1000 == game.monitor.remaining_ms
        assert bool(game.monitor.operation) == ("track" in node)
        assert game.monitor.outcome == Outcome.RUNNING


def test_station_failure_drives_the_local_service_and_event_log():
    game = play("b01")
    service = game.services.linux_hosts["desk-pc"].services["tower.service"]
    assert not service.active
    visit(game, "desk-pc")
    for action in ("inspect", "isolate", "restore"):
        execute(game, "desk-pc", f"soc {action} desk-pc")
    game.monitor.advance(5999)
    assert not service.active
    game.monitor.advance(1)
    assert service.active and not game.monitor.operation.online("desk-pc")
    assert game.services.linux_hosts["desk-pc"].journal[-1].message == "Service recovered"
    execute(game, "desk-pc", "soc release desk-pc")
    assert game.monitor.operation.online("desk-pc")


def test_phantom_pressure_and_kit_costs_are_enforced():
    game = play("r06")
    visit(game, "desk-pc")
    assert game.monitor.detection.level == 33
    assert "scout" in execute(game, "desk-pc", "op kit scout")
    assert "charge spent" in execute(game, "desk-pc", "op boost")
    assert game.monitor.detection.level == 18
    assert "locked" in execute(game, "desk-pc", "op kit courier")
    assert "charge spent" in execute(game, "desk-pc", "op boost")
    assert "Requires" in execute(game, "desk-pc", "op boost")
    assert game.monitor.detection.level == 3


def test_cam_exercise_and_sandbox_still_supply_their_original_tools():
    camera = Gameplay(next((ROOT / "scenarios/skirmish").glob("05-*.yaml")), "Red")
    assert camera.cameras and camera.monitor.operation is None
    for team in ("Blue", "Red"):
        sandbox = Gameplay(ROOT / "scenarios/sandbox/office.yaml", team, sandbox=True)
        assert not sandbox.monitor and not sandbox.terminal.team_commands
        assert any(item.id == "rfid_cloner" for item in sandbox.world.actors[0].inventory)
