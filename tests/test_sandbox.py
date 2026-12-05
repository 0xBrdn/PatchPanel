from pathlib import Path

from patchpanel.core.cabling import EthernetCable, PortRef
from patchpanel.core.sandbox import CampaignProgress, Sandbox
from patchpanel.siem.edr import EndpointEvent

TEMPLATE = Path(__file__).resolve().parents[1] / "scenarios/sandbox/office.yaml"


def test_resume_sandbox_with_staff_and_partially_connected_cable(tmp_path: Path) -> None:
    save = tmp_path / "sandbox.json"
    sandbox = Sandbox.open(TEMPLATE, save)
    sandbox.toggle_staff()
    sandbox.hard = True
    sandbox.open_doors.add("closet-door")
    player = sandbox.world.actors[0]
    player.position = (11, 9)
    cable = next(item for item in player.inventory if isinstance(item, EthernetCable))
    port = PortRef("desk-pc", "eth0")
    sandbox.world.cabling.plug(cable, port)
    sandbox.restock()
    sandbox.save(save)

    restored = Sandbox.open(TEMPLATE, save)
    assert restored.hard and restored.open_doors == {"closet-door"}
    assert restored.world.actors[0].position == (11, 9)
    assert restored.world.cabling.cable_at(port) == cable
    assert len([item for item in restored.world.actors[0].inventory if isinstance(item, EthernetCable)]) == 2
    restored.toggle_staff()
    assert [actor.id for actor in restored.world.actors] == ["player"]


def test_sandbox_exercise_emits_recorded_observations() -> None:
    sandbox = Sandbox.open(TEMPLATE)
    events: list[EndpointEvent] = []
    sandbox.world.cabling.events.subscribe(EndpointEvent, events.append)
    sandbox.start_exercise()
    for _ in range(600):
        sandbox.world.clock.advance()
    assert events and all(event.exercise for event in events)


def test_campaign_progress_survives_restarts_and_repeated_wins(tmp_path: Path) -> None:
    save = tmp_path / "campaign.json"
    progress = CampaignProgress.load(save)
    progress.complete(Path("campaign/first.yaml"), save)
    resumed = CampaignProgress.load(save)
    resumed.complete(Path("campaign/first.yaml"), save)
    resumed.complete(Path("campaign/second.yaml"), save)
    assert CampaignProgress.load(save).completed == {"first.yaml", "second.yaml"}
