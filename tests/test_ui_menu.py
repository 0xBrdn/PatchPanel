import pytest

pygame = pytest.importorskip("pygame")

from patchpanel.ui.menu import main_menu, scenarios

pytestmark = pytest.mark.v1


def test_select_role_and_discovered_mission(tmp_path, monkeypatch):
    folder = tmp_path / "campaign"
    folder.mkdir()
    (folder / "test.yaml").write_text("""duration_ms: 60000
objectives:
  - {id: link, type: link_state, device: desk-pc, port: eth0, up: true}
""")
    choices = scenarios(tmp_path)
    assert [choice.name for choice in choices] == ["Office sandbox", "Campaign · test"]
    keys = iter([pygame.K_RIGHT, pygame.K_DOWN, pygame.K_RIGHT, pygame.K_DOWN, pygame.K_RETURN])
    monkeypatch.setattr(pygame.event, "wait", lambda: pygame.event.Event(pygame.KEYDOWN, key=next(keys)))
    monkeypatch.setattr(pygame.display, "flip", lambda: None)
    pygame.font.init()
    role, layout, monitor = main_menu(pygame.Surface((960, 640)), pygame.font.Font(None, 22), choices)
    assert role == monitor.role == "Red"
    assert monitor.state.world is layout.world
    assert monitor.remaining_ms == 60000
    assert monitor.results == {"link": False}
