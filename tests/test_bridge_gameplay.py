"""Integration checks with the shipped scenarios, without a network listener."""
import asyncio
from pathlib import Path

import pytest

from patchpanel.bridge.gameplay import Gameplay
from patchpanel.bridge.schema import (
    Command, GameAction, Interact, MoveIntent, OpenDevice, PortRef, TerminalComplete, TerminalHelp, TerminalInput, Unplug,
)
from patchpanel.bridge.session import BridgeSession
from patchpanel.bridge.validation import CommandIntake, decode_server_message, encode_message

SCENARIOS = Path(__file__).resolve().parents[1] / "scenarios"
WORLDS = sorted(p for group in ("campaign", "skirmish", "sandbox")
                for p in (SCENARIOS / group).glob("*.yaml") if "addon" not in p.stem)


@pytest.mark.parametrize("path", WORLDS, ids=lambda path: path.stem)
def test_live_world(path: Path) -> None:
    game = Gameplay(path, sandbox=path.parent.name == "sandbox")
    session = BridgeSession(game.world, gameplay=game)
    game.advance(.2)
    snapshot = decode_server_message(encode_message(session._snapshot(0)))
    entities = {(e.kind, e.id): e.fields for e in snapshot.entities}
    player = entities["actor", "player"]
    assert ("room", player["room_id"]) in entities
    assert ("telemetry", "current") in entities
    if not game.sandbox:
        assert entities["mission", "current"]["outcome"] == "Running"
    for (kind, _), fields in entities.items():
        if kind in {"door", "device", "camera"} or fields.get("port_kind") == "wall_jack":
            assert len(fields["position"]) == 2


def test_incident_response_from_live_commands() -> None:
    async def play():
        game = Gameplay(next((SCENARIOS / "campaign").glob("04-*.yaml")))
        session = BridgeSession(game.world, gameplay=game)
        messages = []
        session.start_local(messages.append)
        try:
            telemetry = next(e.fields for e in messages[0].entities if e.kind == "telemetry")
            assert any(row["event"] == "4728" for row in telemetry["events"])
            assert telemetry["packets"][0]["protocol"] == "ARP"
            user = telemetry["accounts"][0]
            intake = CommandIntake()
            endpoint = next(e for e in messages[0].entities if e.id == "spare-laptop:eth0")
            actions = (GameAction("lock_account", "unknown", user["domain"]),
                       GameAction("lock_account", user["account"], user["domain"]),
                       Unplug(endpoint.fields["cable_id"], PortRef("spare-laptop", "eth0")))
            for seq, action in enumerate(actions):
                session.handle_command(intake.decode(encode_message(Command(1, seq, action))))
            await session.tick_diff(force=True)
            assert any(getattr(m, "name", "") == "CommandRejected" for m in messages)
            assert next(e.fields for e in messages[-1].changed if e.kind == "mission")["outcome"] == "Won"
        finally:
            await session.close()

    asyncio.run(play())


def test_containment_and_time_limit() -> None:
    game = Gameplay(next((SCENARIOS / "campaign").glob("06-*.yaml")))
    with pytest.raises(ValueError):
        game.game_action(GameAction("isolate_host", "files-east"))
    game.advance(20)
    telemetry = game.presentation_entities()[0].fields
    assert any(e.get("source") == "edr" for e in telemetry["alerts"])
    game.game_action(GameAction("isolate_host", "files-east"))
    game.advance(.25)
    assert game.mission_entity().fields["objectives"][0]["completed"]
    game.advance(281)
    assert game.mission_entity().fields["outcome"] == "Time expired"


def test_device_sessions_and_assistance() -> None:
    game = Gameplay(next((SCENARIOS / "campaign").glob("01-*.yaml")))
    session = BridgeSession(game.world, gameplay=game)
    session.handle_command(Command(1, 0, OpenDevice("SW1")))
    assert game.terminal.assist(TerminalComplete("SW1", "ena"))[1]["candidates"][0].strip() == "enable"
    assert game.terminal.assist(TerminalHelp("SW1", ""))[1]["lines"]
    rejected = game.terminal.handle_input(TerminalInput("SW1", "invalid-command"))
    assert rejected.fields["output"] and not rejected.fields["closed"]
    session.handle_command(Command(1, 1, OpenDevice("desk-pc")))
    assert game.terminal.assist(TerminalHelp("desk-pc", ""))[1]["lines"]
    assert game.terminal.assist(TerminalComplete("desk-pc", "journa"))[1]["candidates"] == ["journalctl"]


def test_sandbox_door_and_return() -> None:
    game = Gameplay(SCENARIOS / "sandbox" / "office.yaml", sandbox=True)
    session = BridgeSession(game.world, gameplay=game)
    actor = next(a for a in game.world.actors if a.id == "player")
    for seq in range(10):
        session.handle_command(Command(1, seq, MoveIntent((1., 0.))))
    assert actor.position == (16, 10)
    session.handle_command(Command(1, 10, Interact("closet-door")))
    assert actor.room_id == "closet" and actor.position == (18, 10)
    session.handle_command(Command(1, 11, Interact("closet-door")))
    assert actor.room_id == "office" and actor.position == (16, 10)


@pytest.mark.parametrize("preset", ["small_office", "perimeter", "datacenter"])
def test_sandbox_slots(tmp_path: Path, preset: str) -> None:
    path = SCENARIOS / "sandbox" / "office.yaml"
    game = Gameplay(path, sandbox=True, preset=preset, save_dir=tmp_path)
    session = BridgeSession(game.world, gameplay=game)
    session.handle_command(Command(1, 0, MoveIntent((1., 0.))))
    game.game_action(GameAction("save_sandbox", "slot2"))
    restored = Gameplay(path, sandbox=True, preset=preset, save_dir=tmp_path, slot="slot2")
    assert game.world.actors[0].position == restored.world.actors[0].position
    assert game.layout.rooms == restored.layout.rooms
    with pytest.raises(ValueError):
        game.game_action(GameAction("save_sandbox", "../other"))


def test_console_inspection_and_session_resume() -> None:
    game = Gameplay(next((SCENARIOS / "campaign").glob("01-*.yaml")))
    switch = next(d for d in game.world.devices if d.id == "SW1")
    game.open_device(switch)

    def cli(text):
        return game.terminal.handle_input(TerminalInput(switch.id, text)).fields

    assert "2 Ethernet interfaces" in cli("show version")["output"]
    assert "Gi0/1 is down" in cli("sh int gi0/1")["output"]
    assert "Gi0/2" not in cli("sh int status | include Gi0/1")["output"]
    assert cli("en")["prompt"] == "SW1#"
    assert cli("write memory")["output"] == "[OK]"
    assert cli("sh start | include hostname")["output"] == "hostname SW1"
    assert cli("conf t")["prompt"] == "SW1(config)#"
    assert cli("interface Gi0/1")["prompt"] == "SW1(config-if)#"
    game.open_device(switch)
    assert game.terminal.open_session(switch.id).fields["prompt"] == "SW1(config-if)#"
    assert "interfaces" in game.terminal.assist(TerminalHelp("SW1", "do show "))[1]["lines"]
    assert "do show interfaces " in game.terminal.assist(TerminalComplete("SW1", "do show inter"))[1]["candidates"]
    info = cli("do show vlan id 1")
    assert "default" in info["output"] and info["prompt"] == "SW1(config-if)#"
    assert cli("do show nonsense")["prompt"] == "SW1(config-if)#"
    assert cli("end")["prompt"] == "SW1#"
    assert cli("exit")["closed"]
    game.open_device(switch)
    assert game.terminal.open_session(switch.id).fields["prompt"] == "SW1>"


def test_virtual_shell_and_directional_capture() -> None:
    from patchpanel.core.events import PortRef as Endpoint
    from patchpanel.packets.frame import EthernetFrame, L2Payload

    game = Gameplay(next((SCENARIOS / "campaign").glob("01-*.yaml")))
    pc = next(device for device in game.world.devices if device.id == "desk-pc")
    game.open_device(pc)

    def cli(text):
        return game.terminal.handle_input(TerminalInput(pc.id, text)).fields["output"]

    assert cli("hostname") == "desk-pc\n"
    assert cli("printenv USER | sort | uniq | head -n 1 | wc -l") == "1\n"
    assert "operator" in cli("id -un")
    assert "DOWN" in cli("ip -br addr")
    assert "Link detected: no" in cli("ethtool eth0")
    assert "invalid line count" in cli("head -n bad")
    assert "Linux desk-pc" in cli("uname -a")
    assert cli("env | tail -n 0") == ""
    game.advance(3)
    assert "0:00:03" in cli("uptime")
    cable = next(i for actor in game.world.actors for i in actor.inventory if i.id == "desk-lead")
    ref = Endpoint(pc.id, "eth0")
    wiring = game.world.cabling
    wiring.plug(cable, ref)
    wiring.plug(cable, Endpoint("J1"))
    assert "UP" in cli("ip -br link")
    assert "1000Mb/s" in cli("ethtool eth0")
    host = game.services.linux_hosts[pc.id]
    mac = host.interfaces["eth0"][0].mac
    peer = "02:00:00:00:00:77"
    capture = host.captures["eth0"]
    for src, dst in [(mac, peer), (peer, mac)]:
        capture.record(ref, EthernetFrame(src, dst, 0x88B5, L2Payload()))
    assert "RX 1  TX 1" in cli("ip -s link show dev eth0")
    packets = game.presentation_entities()[0].fields["packets"]
    assert [p["capture_index"] for p in packets] == [1, 2]
    assert packets[0]["path"] == [{"id": "desk-lead", "forward": True},
                                  {"id": "rack-lead", "forward": False}]
    assert [p["forward"] for p in packets[1]["path"]] == [False, True]
    wiring.unplug(cable, ref)
    assert game.presentation_entities()[0].fields["packets"] == packets
