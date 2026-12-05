from dataclasses import dataclass
from ipaddress import IPv4Interface
from pathlib import Path
from typing import Literal

import msgspec
import pygame

from patchpanel.cli.ios.mode import IosMode
from patchpanel.cli.ios.session import IosSession
from patchpanel.cli.linux.state import JournalEntry, Service
from patchpanel.ui.linux_console import host_state
from patchpanel.core.gadgets import Gadget
from patchpanel.core.gadgets.cloner import RFIDCloner
from patchpanel.core.gadgets.jammer import Jammer
from patchpanel.core.loader import load_yaml
from patchpanel.core.mission import MissionState, load_objectives
from patchpanel.core.mission_monitor import MissionMonitor, Outcome
from patchpanel.core.topology import configure_npc_population, load_world
from patchpanel.network.switch import Switch
from patchpanel.ui.room_map import RoomMap, example_map
from patchpanel.ui.scenario_incident import IncidentSettings, load_incident
from patchpanel.ui.scenario_nac import NacSettings, configure_nac
from patchpanel.core.settings import Settings
from patchpanel.ui.preferences import Preferences
from patchpanel.ui.theme import ACCENT, BACKGROUND, SURFACE, TEXT, WARNING


class MapLayout(msgspec.Struct, forbid_unknown_fields=True):
    rooms: dict[str, tuple[int, int, int, int]]
    racks: dict[str, tuple[int, int]]
    jacks: dict[str, tuple[int, int]]
    doors: dict[str, tuple[int, int]] = msgspec.field(default_factory=dict)
    break_fixtures: dict[str, dict[Literal["coffee_machine", "vending_machine"], tuple[int, int]]] = msgspec.field(default_factory=dict)
    host_tiles: dict[str, tuple[int, int]] = msgspec.field(default_factory=dict)


@dataclass(frozen=True)
class Scenario:
    name: str
    path: Path | None = None

    def start(self, role: Literal["Blue", "Red"]) -> tuple[RoomMap, MissionMonitor | None]:
        if self.path is None:
            layout = example_map()
            player = next(actor for actor in layout.world.actors if actor.id == "player")
            player.inventory.extend((Gadget("badusb"), Gadget("lan_tap", uses=1),
                                     Jammer(id="jammer", radius_tiles=3, duration_ticks=120),
                                     RFIDCloner(id="rfid_cloner", radius_tiles=2, dwell_ticks=120)))
            return layout, None
        settings = load_yaml(self.path)
        if "role" in settings and role != settings["role"]:
            raise ValueError(f"Select the {settings['role']} Team for this scenario")
        if "topology" in settings:
            world = load_world(self.path.parent / settings["topology"])
            tiles = msgspec.convert(settings["layout"], MapLayout)
            layout = RoomMap(world, {name: pygame.Rect(bounds) for name, bounds in tiles.rooms.items()},
                             tiles.doors, tiles.racks, tiles.jacks, host_tiles=tiles.host_tiles, break_fixtures=tiles.break_fixtures)
            layout.ios_devices.update((d.id, Switch(d)) for d in world.devices if d.kind in ("switch", "router"))
        else:
            layout = example_map()
        if "npcs" in settings or "npc_population_cap" in settings:
            configure_npc_population(layout.world, settings, self.path)
        if "nac" in settings:
            configure_nac(layout, msgspec.convert(settings["nac"], NacSettings))
        configs = msgspec.convert(settings.get("initial_ios", {}), dict[str, list[str]])
        for name, commands in configs.items():
            session = IosSession(name, IosMode.CONFIG, layout.ios_devices[name], layout.world.cabling)
            for command in commands:
                session.execute(command)
        addresses = msgspec.convert(settings.get("host_addresses", {}), dict[str, dict[str, str]])
        for name, interfaces in addresses.items():
            state = host_state(layout, name)
            for port, cidr in interfaces.items():
                address = IPv4Interface(cidr)
                nic, _ = state.interfaces[port]
                nic.address = address.ip
                state.interfaces[port] = nic, address.network.prefixlen
        if "incident" in settings:
            load_incident(layout, msgspec.convert(settings["incident"], IncidentSettings))
        journals = msgspec.convert(settings.get("journal", {}), dict[str, list[JournalEntry]])
        for name, entries in journals.items():
            if not any(device.id == name for device in layout.world.devices):
                raise ValueError(f"Unknown journal host: {name}")
            host_state(layout, name).journal.extend(entries)
        services = msgspec.convert(settings.get("services", {}), dict[str, dict[str, Service]])
        for name, units in services.items():
            if not any(device.id == name for device in layout.world.devices):
                raise ValueError(f"Unknown service host: {name}")
            host_state(layout, name).services.update(units)
        state = MissionState(layout.world, layout.ios_devices, layout.firewalls, {d.name: d for d in layout.domains}, layout.linux_hosts)
        monitor = MissionMonitor(load_objectives(self.path), state, role=role, duration_ms=settings["duration_ms"],
                                 detection_limit=settings.get("detection_limit", 100))
        return layout, monitor


def scenarios(root: Path) -> list[Scenario]:
    choices = [Scenario("Office sandbox")]
    for folder, category in (("campaign", "Campaign"), ("skirmish", "Skirmish")):
        for path in sorted((root / folder).glob("*")):
            if path.is_file() and path.suffix.lower() in {".yaml", ".yml", ".json"}:
                title = path.stem.replace("_", " ").replace("-", " ")
                choices.append(Scenario(f"{category} · {title}", path))
    return choices


def main_menu(screen, font, choices: list[Scenario], settings: Settings | None = None,
              campaign: dict[Path, MissionMonitor] | None = None):
    campaign = {} if campaign is None else campaign
    chapters = {c.path for c in choices if c.path and c.path.parent.name == "campaign"}
    completed = {path for path, monitor in campaign.items() if monitor.outcome == Outcome.WON}
    roles = ("Blue", "Red")
    role = scenario = focus = 0
    error = ""
    briefing = ""
    title_font = pygame.font.Font(None, 52)
    while True:
        screen.fill(BACKGROUND)
        x, y = 80, 28
        screen.blit(title_font.render("PatchPanel", True, TEXT), (x, y))
        progress = f"Campaign   {len(completed & chapters)}/{len(chapters)} chapters complete"
        screen.blit(font.render(progress, True, ACCENT), (x, y + 54))
        mark = "   (complete)" if choices[scenario].path in completed else ""
        options = (f"Role      ‹  {roles[role]} Team  ›", f"Scenario      {choices[scenario].name}{mark}",
                   "Start", "Office sandbox", "Map editor preview", "Settings and character", "Quit")
        for i, label in enumerate(options):
            row = pygame.Rect(x, y + 80 + i * 44, screen.get_width() - 2 * x, 40)
            if i == focus:
                screen.fill(SURFACE, row)
                screen.fill(ACCENT, (row.x, row.y, 3, row.height))
            screen.blit(font.render(label, True, TEXT), (row.x + 14, row.y + 13))
        hint = "Up/Down: navigate    Left/Right: change    Enter: select    Esc: quit"
        screen.blit(font.render(hint, True, TEXT), (x, y + 400))
        if briefing and not error:
            for i, line in enumerate(briefing.splitlines()):
                screen.blit(font.render(line, True, TEXT), (x, y + 435 + i * font.get_linesize()))
        if error:
            screen.blit(font.render(error, True, WARNING), (x, y + 435))
        pygame.display.flip()
        event = pygame.event.wait()
        if event.type == pygame.QUIT:
            return None
        if event.type != pygame.KEYDOWN:
            continue
        key = event.key
        if key == pygame.K_ESCAPE:
            return None
        if key in (pygame.K_UP, pygame.K_DOWN):
            focus = (focus + (1 if key == pygame.K_DOWN else -1)) % len(options)
        elif key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_RETURN, pygame.K_KP_ENTER):
            step = -1 if key == pygame.K_LEFT else 1
            if focus == 0:
                role = (role + step) % len(roles)
            elif focus == 1:
                scenario = (scenario + step) % len(choices)
                error = briefing = ""
                path = choices[scenario].path
                if path is not None:
                    try:
                        briefing = str(load_yaml(path).get("briefing", ""))
                    except (OSError, ValueError) as exc:
                        error = str(exc)
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                if focus == 6:
                    return None
                if focus == 4:
                    preview = example_map()
                    preview.draw(screen)
                    screen.blit(font.render("Map editor preview   [Esc] Back", True, TEXT, SURFACE), (12, 12))
                    pygame.display.flip()
                    while True:
                        event = pygame.event.wait()
                        if event.type == pygame.QUIT:
                            return None
                        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                            break
                    continue
                if focus == 5:
                    editor = Preferences(settings if settings is not None else Settings.load())
                    while True:
                        editor.draw(screen, font)
                        pygame.display.flip()
                        event = pygame.event.wait()
                        if event.type == pygame.QUIT:
                            return None
                        if editor.handle(event):
                            break
                    continue
                try:
                    choice = choices[0] if focus == 3 else choices[scenario]
                    layout, monitor = choice.start(roles[role])
                except (OSError, KeyError, ValueError) as exc:
                    error = f"Cannot start scenario: {exc}"
                else:
                    if choice.path in chapters and choice.path not in completed and monitor is not None:
                        campaign[choice.path] = monitor
                    return roles[role], layout, monitor
