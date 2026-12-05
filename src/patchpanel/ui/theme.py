from functools import cache
from pathlib import Path

import pygame

from patchpanel.core.loader import load_yaml

BACKGROUND = (18, 22, 28)
SURFACE = (32, 40, 50)
TEXT = (227, 233, 239)
ACCENT = (86, 196, 187)
WARNING = (244, 185, 88)
ERROR = (230, 102, 102)


@cache
def status_colors(color_blind: bool) -> tuple[tuple[int, int, int], ...]:
    if not color_blind:
        return ACCENT, WARNING, ERROR
    path = Path(__file__).resolve().parents[3] / "assets/palettes/v2.yaml"
    palette = load_yaml(path)["color_blind_safe"]
    return tuple(pygame.Color(palette[name])[:3] for name in ("accent", "warning", "alarm"))
