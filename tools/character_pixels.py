"""Draw the character sheets on a 16-pixel grid before nearest-neighbor scaling."""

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
ACTIONS = ("typing", "cable_plugging", "badge_swipe", "rack_opening", "tablet_hacking", "carrying")
DIRECTIONS = ("south", "west", "east", "north")


def draw_action(image: pygame.Surface, action: str, phase: int, side: bool, north: bool, shoulder: int) -> None:
    x = 11 if side else 8
    y = shoulder + (0 if north else 3)
    reach = (0, 1, 2, 1)[phase]
    left = (x - 3, y)
    right = (x + 2, y)

    if action == "typing":
        image.fill(INK, (x - 4, y, 9, 3))
        for key in range(x - 3, x + 5, 2):
            image.fill(LIGHT, (key, y + 1, 1, 1))
        left = (x - 3 + phase // 2, y - phase % 2)
        right = (x + 2 - phase // 2, y - (1 - phase % 2))
    elif action == "cable_plugging":
        tip = x + (0, 2, 3, 1)[phase]
        pygame.draw.lines(image, "#48cfb5", False, [(x - 5, y + 4), (x - 2, y + 4), (tip - 1, y)])
        image.fill(LIGHT, (tip, y - 1, 2, 2))
        right = (tip - 1, y + 1)
    elif action == "badge_swipe":
        card = x - 3 + (0, 2, 4, 1)[phase]
        image.fill(INK, (x + 2, y - 2, 3, 5))
        image.fill("#48cfb5", (x + 3, y - 1, 1, 1))
        image.fill(LIGHT, (card, y, 3, 3))
        image.fill(PANTS, (card, y + 1, 3, 1))
        right = (card, y + 2)
    elif action == "rack_opening":
        width = (2, 4, 6, 3)[phase]
        hinge = x + 3
        image.fill(INK, (hinge - width, y - 3, width + 1, 7))
        image.fill(PANTS, (hinge - width + 1, y - 2, width - 1, 5))
        image.fill(LIGHT, (hinge - width, y, 1, 2))
        right = (hinge - width - 1, y + 1)
    elif action == "tablet_hacking":
        image.fill(INK, (x - 3, y - 2, 7, 5))
        image.fill(PANTS, (x - 2, y - 1, 5, 3))
        image.fill("#48cfb5", (x - 2, y - 1, phase + 1, 1))
        left = (x - 3, y + 2)
        right = (x + 2 - reach, y + phase % 2)
    else:
        image.fill(INK, (x - 4, y - 1, 8, 5))
        image.fill("#b78b63", (x - 3, y, 6, 3))
        image.fill("#e1be8f", (x - 1, y, 2, 2))
        left, right = (x - 4, y + 2), (x + 3, y + 2)

    for sign, hand in ((-1, left), (1, right)):
        pygame.draw.line(image, PANTS, (8 + sign * (1 if side else 3), shoulder), hand)
        image.fill(SKIN, (*hand, 1, 2))


UNIFORMS = {
    "employee": "#9cc4dd",
    "it_technician": "#cfaa39",
    "security_guard": "#394e75",
    "visitor": "#a57892",
    "cleaner": "#568f84",
}


def draw_uniform(image: pygame.Surface, role: str, torso: pygame.Rect, direction: str) -> None:
    fabric = torso.inflate(-2, -2)
    image.fill(UNIFORMS[role], fabric)
    x, y = fabric.midtop
    front = direction != "north"
    if role == "employee":
        if front:
            image.fill("#723f52", (x, y + 1, 1, fabric.height - 1))
            image.fill(LIGHT, (x - 1, y, 3, 1))
    elif role == "it_technician":
        image.fill("#f3e8b6", (fabric.left, y + 2, fabric.width, 1))
        if front:
            image.fill(INK, (x, y, 1, fabric.height))
    elif role == "security_guard":
        image.fill(INK, (fabric.left, fabric.bottom - 1, fabric.width, 1))
        if front:
            image.fill("#e3b75b", (fabric.right - 2, y + 1, 2, 1))
    elif role == "visitor" and front:
        image.fill(INK, (x, y, 1, 2))
        image.fill("#f7f1dc", (x - 1, y + 2, 3, 2))
        image.set_at((x - 1, y + 3), "#b65f46")
    elif role == "cleaner":
        image.fill("#bdd4c6", (fabric.left, y, 1, 2))
        image.fill("#bdd4c6", (fabric.right - 1, y, 1, 2))
        if front:
            image.fill("#335c59", (x - 1, y + 2, 2, 2))


def frame(action: str, direction: str, phase: int, role: str | None = None) -> pygame.Surface:
    image = pygame.Surface((16, 16), pygame.SRCALPHA)
    side = direction in ("east", "west")
    stride = {"idle": 0, "walk": 2, "sneak": 1, "run": 3, "carrying": 2}.get(action, 0)
    step = (1, 0, -1, 0)[phase] * stride
    crouch = 2 if action == "sneak" else 0
    bob = phase % 2 if stride else int(action == "idle" and phase == 2)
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
    if role is not None:
        draw_uniform(image, role, torso, direction)
    if action in ACTIONS:
        draw_action(image, action, phase, side, direction == "north", shoulder)
    else:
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
    if role == "security_guard":
        image.fill("#394e75", (cx - 2, shoulder - 6, 5, 2))
        image.fill(INK, (cx - 3, shoulder - 4, 8 if side else 7, 1))
        if direction != "north":
            image.set_at((cx + int(side), shoulder - 5), "#e3b75b")
    if direction == "west":
        image = pygame.transform.flip(image, True, False)
    return pygame.transform.scale(image, (32, 32))


def generate(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    actions = ("idle", "walk", "sneak", "run", *ACTIONS)
    skins = {role: pygame.Surface(((2 + 4 * (len(actions) - 1)) * 32, len(DIRECTIONS) * 32), pygame.SRCALPHA) for role in UNIFORMS}
    offset = 0
    for action in actions:
        frames = 2 if action == "idle" else 4
        sheet = pygame.Surface((32 * frames, 32 * len(DIRECTIONS)), pygame.SRCALPHA)
        for row, direction in enumerate(DIRECTIONS):
            for column in range(frames):
                phase = column * 2 if action == "idle" else column
                sheet.blit(frame(action, direction, phase), (column * 32, row * 32))
                for role, skin in skins.items():
                    skin.blit(frame(action, direction, phase, role), ((offset + column) * 32, row * 32))
        pygame.image.save(sheet, root / f"{action}.png")
        offset += frames

    folder = root / "npc"
    folder.mkdir(exist_ok=True)
    for role, skin in skins.items():
        pygame.image.save(skin, folder / f"{role}.png")


if __name__ == "__main__":
    generate(Path(__file__).resolve().parents[1] / "assets/sprites/characters")
