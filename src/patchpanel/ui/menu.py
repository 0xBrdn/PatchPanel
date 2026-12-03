from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import pygame

from patchpanel.core.loader import load_yaml
from patchpanel.core.mission import MissionState, load_objectives
from patchpanel.core.mission_monitor import MissionMonitor
from patchpanel.ui.room_map import RoomMap, example_map
from patchpanel.ui.theme import ACCENT, BACKGROUND, SURFACE, TEXT, WARNING


@dataclass(frozen=True)
class Scenario:
    name: str
    path: Path | None = None

    def start(self, role: Literal["Blue", "Red"]) -> tuple[RoomMap, MissionMonitor | None]:
        layout = example_map()
        if self.path is None:
            return layout, None
        settings = load_yaml(self.path)
        state = MissionState(layout.world, layout.ios_devices, layout.firewalls, {d.name: d for d in layout.domains})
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


def main_menu(screen, font, choices: list[Scenario]):
    roles = ("Blue", "Red")
    role = scenario = focus = 0
    error = ""
    title_font = pygame.font.Font(None, 52)
    while True:
        screen.fill(BACKGROUND)
        x, y = 100, 100
        screen.blit(title_font.render("PatchPanel", True, TEXT), (x, y))
        options = (f"Role      ‹  {roles[role]} Team  ›", f"Scenario      {choices[scenario].name}",
                   "Start", "Quit")
        for i, label in enumerate(options):
            row = pygame.Rect(x, y + 80 + i * 58, screen.get_width() - 2 * x, 48)
            if i == focus:
                screen.fill(SURFACE, row)
                screen.fill(ACCENT, (row.x, row.y, 3, row.height))
            screen.blit(font.render(label, True, TEXT), (row.x + 14, row.y + 13))
        hint = "Up/Down: navigate    Left/Right: change    Enter: select    Esc: quit"
        screen.blit(font.render(hint, True, TEXT), (x, y + 335))
        if error:
            screen.blit(font.render(error, True, WARNING), (x, y + 375))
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
                error = ""
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                if focus == 3:
                    return None
                try:
                    layout, monitor = choices[scenario].start(roles[role])
                except (OSError, KeyError, ValueError) as exc:
                    error = f"Cannot start scenario: {exc}"
                else:
                    return roles[role], layout, monitor
