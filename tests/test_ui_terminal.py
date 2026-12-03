import pytest

pygame = pytest.importorskip("pygame")

from patchpanel.ui.terminal import Terminal

pytestmark = pytest.mark.v1


@pytest.fixture
def terminal():
    pygame.font.init()
    return Terminal(str.upper, lambda: "> ", complete=lambda prefix: prefix + "ow", help_text=lambda prefix: prefix + "?")


def press(terminal, key, text=""):
    return terminal.handle(pygame.event.Event(pygame.KEYDOWN, key=key, unicode=text))


def test_edit_complete_help_and_history(terminal):
    press(terminal, pygame.K_s, "sh!")
    press(terminal, pygame.K_LEFT)
    press(terminal, pygame.K_TAB)
    press(terminal, pygame.K_SLASH, "?")
    assert terminal.line == "show!"
    assert terminal.output[-1] == "show?"
    press(terminal, pygame.K_DELETE)
    press(terminal, pygame.K_RETURN)
    assert list(terminal.output)[-2:] == ["> show", "SHOW"]
    press(terminal, pygame.K_x, "x")
    press(terminal, pygame.K_UP)
    assert terminal.line == "show"
    press(terminal, pygame.K_DOWN)
    assert terminal.line == "x"


def test_scrolling_changes_visible_output_and_preserves_input(terminal):
    screen = pygame.Surface((220, 100))
    terminal.write("\n".join(str(i) for i in range(40)))
    press(terminal, pygame.K_x, "x")
    terminal.draw(screen, screen.get_rect())
    bottom = pygame.image.tobytes(screen, "RGB")
    press(terminal, pygame.K_PAGEUP)
    terminal.draw(screen, screen.get_rect())
    assert pygame.image.tobytes(screen, "RGB") != bottom
    press(terminal, pygame.K_PAGEDOWN)
    terminal.draw(screen, screen.get_rect())
    assert pygame.image.tobytes(screen, "RGB") == bottom
    assert terminal.line == "x"
