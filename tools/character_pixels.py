"""Draw the base movement sheets on a 16-pixel grid before nearest-neighbor scaling."""

from pathlib import Path

import pygame

INK = "#182230"
PANTS = "#536777"
SHIRT = "#8d9ba4"
LIGHT = "#c5d1ce"
SKIN = "#e8ae81"
HAIR = "#634537"

HEADS = {
    "south": ("..hhh..", ".hHHHh.", "hHHHHHh", "hsssssH", ".sksks.", "..sss.."),
    "north": ("..hhh..", ".hHHHh.", "hHHHHHh", "hHHHHHh", ".hHHHh.", "..hsh.."),
    "east":  ("..hhh..", ".hHHHh.", "hHHHHhh", "hHHsss.", ".HHsksS", "..hssS."),
}
HEAD_COLORS = {"h": INK, "H": HAIR, "s": SKIN, "S": "#c98c68", "k": INK}
DIRECTIONS = ("south", "west", "east", "north")


def frame(action: str, direction: str, phase: int) -> pygame.Surface:
    image = pygame.Surface((16, 16), pygame.SRCALPHA)
    side = direction in ("east", "west")
    stride = {"idle": 0, "walk": 2, "sneak": 1, "run": 3}[action]
    step = (1, 0, -1, 0)[phase] * stride
    crouch = 2 if action == "sneak" else 0
    bob = (phase % 2 if action != "idle" else int(phase == 2))
    shoulder = 7 + crouch + bob
    hip = 11 + crouch
    lean = int(side and action in ("sneak", "run"))
    cx = 8 + lean

    for sign in (-1, 1):
        x = 8 + sign * (1 if side else 2)
        foot = x + sign * step if side else x
        floor = 14 - (int(sign * step < 0) * min(stride, 2))
        pygame.draw.line(image, PANTS, (x, hip), (foot, floor), 2)
        image.fill(INK, (foot - 1, floor, 3, 1))

    width = 5 if side else 7
    torso = pygame.Rect(cx - width // 2, shoulder - 1, width, hip - shoulder + 3)
    pygame.draw.rect(image, INK, torso, border_radius=1)
    image.fill(SHIRT, torso.inflate(-2, -2))
    image.fill(LIGHT, (torso.left + 1, shoulder, 2, 1))
    for sign in ((1,) if side else (-1, 1)):
        x = cx if side else cx + sign * 3
        hand = x - step if side else x + sign
        y = shoulder + 3 - int(action == "run") - int(not side and sign * step > 0)
        pygame.draw.line(image, PANTS, (x, shoulder), (hand, y), 2)
        image.fill(SKIN, (hand, y, 2, 1))

    head = HEADS["east" if side else direction]
    for y, row in enumerate(head, shoulder - 6):
        for x, pixel in enumerate(row, cx - 3):
            if pixel != ".":
                image.set_at((x, y), HEAD_COLORS[pixel])
    if direction == "west":
        image = pygame.transform.flip(image, True, False)
    return pygame.transform.scale(image, (32, 32))


def generate(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    for action in ("idle", "walk", "sneak", "run"):
        frames = 2 if action == "idle" else 4
        sheet = pygame.Surface((32 * frames, 32 * len(DIRECTIONS)), pygame.SRCALPHA)
        for row, direction in enumerate(DIRECTIONS):
            for column in range(frames):
                phase = column * 2 if action == "idle" else column
                sheet.blit(frame(action, direction, phase), (column * 32, row * 32))
        pygame.image.save(sheet, root / f"{action}.png")


if __name__ == "__main__":
    generate(Path(__file__).resolve().parents[1] / "assets/sprites/characters")
