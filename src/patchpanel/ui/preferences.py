from copy import deepcopy
from functools import lru_cache

import pygame

from patchpanel.core.settings import Settings
from patchpanel.ui.render.character import CharacterLayer
from patchpanel.ui.room_map import sprite_atlas
from patchpanel.ui.theme import ACCENT, BACKGROUND, SURFACE, TEXT


@lru_cache(maxsize=256)
def player_sprite(sprite: str, skin: str, shirt: str, hat: str | None, vest: str | None) -> pygame.Surface:
    image = CharacterLayer(sprite, palette={"#e8ae81": skin, "#8d9ba4": shirt}).image(sprite_atlas())
    bounds = image.get_bounding_rect()
    top = bounds.top
    width = max(image.get_width(), 1)
    if hat:
        pygame.draw.rect(image, "#354967", (max(bounds.left, 1), top, max(width - 2, 2), 2))
        image.fill("#182230", (max(bounds.left, 0), min(top + 2, image.get_height() - 1), max(width - 1, 1), 1))
    if vest:
        mid = bounds.left + max(bounds.width // 3, 1)
        for x in (mid, mid + max(bounds.width // 3, 1)):
            if 0 <= x < image.get_width():
                image.fill("#d2ab37", (x, min(top + 3, image.get_height() - 2), 1, 3))
                image.fill("#fff0b0", (x, min(top + 5, image.get_height() - 1), 1, 1))
    return image


class Preferences:
    groups = ("volumes", "keybinds", "accessibility", "player_look")
    titles = ("Volume", "Controls", "Accessibility", "Character creator")
    colors = ("#497AA3", "#334455", "#E8AE81", "#965E43", "#48CFB5", "#B77291", "#E4C472")

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.draft = deepcopy(settings)
        self.tab = self.row = 0
        self.editing = False
        self.text = ""
        self.notice = ""

    def handle(self, event: pygame.event.Event) -> bool:
        if event.type != pygame.KEYDOWN:
            return False
        key = event.key
        group = getattr(self.draft, self.groups[self.tab])
        fields = group.__struct_fields__
        field = fields[self.row]
        value = getattr(group, field)
        if self.editing:
            if key == pygame.K_ESCAPE and not (self.tab == 1 and field == "cancel"):
                self.editing = False
            elif self.tab == 1:
                name = pygame.key.name(key)
                for other in fields:
                    bound = getattr(group, other)
                    if other != field and name in (bound if isinstance(bound, tuple) else (bound,)):
                        self.notice = "Key already assigned"
                        return False
                setattr(group, field, (name,) if isinstance(value, tuple) else name)
                self.editing = False
            elif key == pygame.K_RETURN:
                if self.text.strip():
                    setattr(group, field, self.text.strip())
                    self.editing = False
            elif key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            elif text := getattr(event, "unicode", ""):
                if text.isprintable():
                    self.text += text
        elif key == pygame.K_ESCAPE:
            return True
        elif key == pygame.K_F2:
            try:
                self.draft.save()
            except (OSError, ValueError) as error:
                self.notice = str(error)
            else:
                for name in self.groups:
                    setattr(self.settings, name, getattr(self.draft, name))
                return True
        elif key == pygame.K_TAB:
            self.tab = (self.tab + 1) % len(self.groups)
            self.row = 0
        elif key in (pygame.K_UP, pygame.K_DOWN):
            self.row = (self.row + (1 if key == pygame.K_DOWN else -1)) % len(fields)
        elif key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_RETURN):
            step = -1 if key == pygame.K_LEFT else 1
            if self.tab == 1 or field == "name":
                self.editing = True
                self.text = value if field == "name" else ""
            elif self.tab == 0:
                setattr(group, field, round(max(0, min(1, value + step * 0.05)), 2))
            elif field == "text_scale":
                group.text_scale = max(0.75, min(2, value + step * 0.25))
            elif isinstance(value, bool):
                setattr(group, field, not value)
            elif field.endswith("_color"):
                index = self.colors.index(value) if value in self.colors else -1
                setattr(group, field, self.colors[(index + step) % len(self.colors)])
            else:
                setattr(group, field, None if value else ("cap" if field == "hat" else "reflective"))
        return False

    def draw(self, screen: pygame.Surface, font: pygame.font.Font) -> None:
        screen.fill(BACKGROUND)
        screen.blit(font.render(self.titles[self.tab], True, ACCENT), (32, 24))
        group = getattr(self.draft, self.groups[self.tab])
        rows = max(1, (screen.get_height() - 172) // 33)
        first = max(0, self.row - rows + 1)
        for i, field in enumerate(group.__struct_fields__[first:first + rows], start=first):
            value = getattr(group, field)
            if isinstance(value, tuple):
                value = " / ".join(value)
            if i == self.row and self.editing:
                value = "Press a key" if self.tab == 1 else self.text + "|"
            y = 72 + 33 * (i - first)
            color = ACCENT if i == self.row else TEXT
            screen.blit(font.render(field.replace("_", " ").title(), True, color), (32, y))
            screen.blit(font.render(str(value), True, color), (240, y))
            if self.tab == 0:
                screen.fill(SURFACE, (320, y + 6, 200, 8))
                screen.fill(color, (320, y + 6, round(200 * value), 8))
        if self.tab == 3:
            look = self.draft.player_look
            sprite = player_sprite("body_idle_south_0", look.body_color, look.outfit_color, look.hat, look.vest)
            screen.blit(pygame.transform.scale(sprite, (128, 128)), (500, 60))
        screen.blit(font.render(self.notice, True, TEXT), (32, screen.get_height() - 88))
        hint = "[Tab] Section   [Up/Down] Select   [Left/Right/Enter] Edit   [F2] Save   [Esc] Cancel"
        screen.blit(font.render(hint, True, TEXT), (32, screen.get_height() - 48))
