from pathlib import Path

import pygame
import pytest

from patchpanel.core import settings
from patchpanel.core.settings import Settings
from patchpanel.ui.preferences import Preferences, player_sprite


def press(editor: Preferences, key: int, text: str = "") -> bool:
    return editor.handle(pygame.event.Event(pygame.KEYDOWN, key=key, unicode=text))


def test_preferences_apply_only_on_save(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "settings_path", lambda: tmp_path / "settings.json")
    original = Settings()
    editor = Preferences(original)
    press(editor, pygame.K_LEFT)
    press(editor, pygame.K_TAB)
    press(editor, pygame.K_RETURN)
    press(editor, pygame.K_z)
    press(editor, pygame.K_TAB)
    press(editor, pygame.K_RETURN)
    press(editor, pygame.K_TAB)
    press(editor, pygame.K_DOWN)
    press(editor, pygame.K_RIGHT)
    assert original == Settings()
    assert press(editor, pygame.K_F2)
    assert original == Settings.load()
    assert original.volumes.master == 0.95
    assert original.accessibility.reduced_flashing
    assert original.keybinds.move_up == ("z",)
    assert original.player_look.body_color != Settings().player_look.body_color


def test_character_preview_reflects_clothing() -> None:
    args = ("body_idle_south_0", "#aa7755", "#223344")
    plain = player_sprite(*args, None, None)
    uniform = player_sprite(*args, "cap", "reflective")
    assert pygame.image.tobytes(plain, "RGBA") != pygame.image.tobytes(uniform, "RGBA")
