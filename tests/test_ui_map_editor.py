from pathlib import Path

import pygame
import pytest

from patchpanel.core.editor import MapCable, MapEditor, MapRoom
from patchpanel.ui.editor import ACTIONS, TOOLS, EditorScreen, center, run_editor


def test_palette_edits_and_saves_current_floor(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def click(position: tuple[int, int]) -> pygame.event.Event:
        return pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=position)

    def button(label: str) -> pygame.event.Event:
        return click((20, 20 + (TOOLS + ACTIONS).index(label) * 36))

    events = iter(
        [
            button("Floor up"),
            click(center((1, 1))),
            click(center((5, 5))),
            button("Workstation"),
            click(center((2, 2))),
            click(center((4, 4))),
            button("Cable"),
            click(center((2, 2))),
            click(center((4, 4))),
            button("Erase"),
            click(center((2, 2))),
            button("Undo"),
            button("Redo"),
            button("Undo"),
            button("Save YAML"),
            pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE),
        ]
    )
    monkeypatch.setattr(pygame.event, "wait", lambda: next(events))
    monkeypatch.setattr(pygame.display, "flip", lambda: None)
    pygame.font.init()
    path = tmp_path / "map.yaml"
    assert run_editor(pygame.Surface((960, 640)), pygame.font.Font(None, 22), path)
    room, _, _, cable = MapEditor.load(path).document.elements
    assert isinstance(room, MapRoom) and room.floor == 1
    assert isinstance(cable, MapCable)


def test_play_test_uses_map_collision_and_preserves_history(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    editor = EditorScreen(tmp_path / "map.yaml")
    editor.place((0, 0))
    editor.place((3, 3))
    editor.tool = "Plant"
    editor.place((1, 0))
    original = editor.model.document
    positions = []
    batches = iter(
        [[pygame.event.Event(pygame.KEYDOWN, key=key)] for key in (pygame.K_RIGHT, pygame.K_DOWN, pygame.K_ESCAPE)]
    )
    monkeypatch.setattr(pygame.event, "get", lambda: next(batches))
    monkeypatch.setattr(pygame.display, "flip", lambda: None)
    monkeypatch.setattr(pygame.draw, "circle", lambda screen, color, point, radius: positions.append(point))
    pygame.font.init()
    assert editor.play_test(pygame.Surface((960, 640)), pygame.font.Font(None, 22))
    assert positions == [center((0, 0)), center((0, 1))]
    assert editor.model.document == original
    assert editor.model.undo()
