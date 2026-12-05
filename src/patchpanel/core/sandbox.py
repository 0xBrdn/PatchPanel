from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Literal

import msgspec

from patchpanel.core.actor import Badge
from patchpanel.core.cabling import EthernetCable
from patchpanel.core.gadgets import BlankCard
from patchpanel.core.npc import NPC, Role
from patchpanel.core.topology import World, load_world, restore_world, world_record
from patchpanel.siem.replay import TelemetryReplay


def write_save(path: Path, record: object) -> None:
    data = msgspec.json.encode(record)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete_on_close=False) as pending:
        pending.write(data)
        pending.close()
        Path(pending.name).replace(path)


class CampaignProgress(msgspec.Struct):
    completed: set[str] = msgspec.field(default_factory=set)
    version: Literal[1] = 1

    @classmethod
    def load(cls, path: Path) -> "CampaignProgress":
        try:
            return msgspec.json.decode(path.read_bytes(), type=cls)
        except FileNotFoundError:
            return cls()

    def complete(self, chapter: Path, path: Path) -> None:
        if chapter.name not in self.completed:
            completed = self.completed | self.load(path).completed | {chapter.name}
            write_save(path, CampaignProgress(completed))
            self.completed = completed


class SandboxSave(msgspec.Struct):
    world: dict[str, object]
    hard: bool
    open_doors: set[str]
    version: Literal[1] = 1


class Sandbox:
    def __init__(self, world: World, hard: bool = False) -> None:
        self.world = world
        self.hard = hard
        self.open_doors: set[str] = set()

    @classmethod
    def open(cls, template: Path, save: Path | None = None) -> "Sandbox":
        if save is not None:
            try:
                record = msgspec.json.decode(save.read_bytes(), type=SandboxSave)
            except FileNotFoundError:
                pass
            else:
                sandbox = cls(restore_world(record.world), record.hard)
                sandbox.open_doors = record.open_doors
                return sandbox
        sandbox = cls(load_world(template))
        sandbox.restock()
        return sandbox

    def save(self, path: Path) -> None:
        write_save(path, SandboxSave(world_record(self.world), self.hard, self.open_doors))

    def restock(self) -> None:
        actor = next(actor for actor in self.world.actors if actor.id == "player")
        cables = [item for item in actor.inventory if isinstance(item, EthernetCable)]
        if all(self.world.cabling.ports_for(cable) for cable in cables):
            used = {c.id for c in (*cables, *self.world.cables, *self.world.cabling.connected_cables())}
            number = 1
            while f"patch-{number}" in used:
                number += 1
            actor.inventory.append(EthernetCable(f"patch-{number}"))
        if not any(isinstance(item, BlankCard) for item in actor.inventory):
            used_cards = {item.id for item in actor.inventory}
            number = 1
            while f"card-{number}" in used_cards:
                number += 1
            actor.inventory.append(BlankCard(f"card-{number}"))

    def toggle_staff(self) -> None:
        actors = self.world.actors
        staff = next((actor for actor in actors if actor.id == "technician"), None)
        if staff:
            actors.remove(staff)
        else:
            actors.append(NPC("technician", "office", (12, 10), [Badge("service-pass", 1)], role=Role.IT_TECHNICIAN))

    def start_exercise(self) -> None:
        TelemetryReplay.ransomware_exercise().start(self.world.clock, self.world.cabling.events)
