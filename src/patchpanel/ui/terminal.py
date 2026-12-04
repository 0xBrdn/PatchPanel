from collections import deque
from collections.abc import Callable

import pygame

from patchpanel.ui.theme import ACCENT, BACKGROUND, SURFACE, TEXT


class Terminal:
    def __init__(
        self, execute: Callable[[str], str | None], prompt: Callable[[], str], *,
        complete: Callable[[str], str] | None = None,
        hidden_input: Callable[[], bool] = lambda: False,
        help_text: Callable[[str], str] | None = None,
    ):
        self.hidden_input = hidden_input
        self.execute = execute
        self.prompt = prompt
        self.complete = complete
        self.help_text = help_text
        self.output: deque[str] = deque(maxlen=1000)
        self.history: list[str] = []
        self.line = ""
        self.cursor = 0
        self._history_index = 0
        self._draft = ""
        self._scroll = 0
        self._page = 1
        self._font = pygame.font.SysFont("monospace", 16)

    def write(self, text: str) -> None:
        self.output.extend(text.expandtabs(4).splitlines())

    def _recall(self, direction: int) -> None:
        if self._history_index == len(self.history):
            self._draft = self.line
        self._history_index = max(0, min(len(self.history), self._history_index + direction))
        self.line = self._draft if self._history_index == len(self.history) else self.history[self._history_index]
        self.cursor = len(self.line)

    def handle(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEWHEEL:
            self._scroll = max(0, self._scroll + 3 * event.y)
            return True
        if event.type != pygame.KEYDOWN:
            return False
        key = event.key
        before, after = self.line[:self.cursor], self.line[self.cursor:]
        typed = getattr(event, "unicode", "")
        hidden = self.hidden_input()
        if key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.write(self.prompt() + ("" if hidden else self.line) + "\n")
            if not hidden and self.line.strip():
                self.history.append(self.line)
            result = self.execute(self.line)
            if result:
                self.write(result)
            self.line = ""
            self.cursor = self._scroll = 0
            self._history_index = len(self.history)
        elif not hidden and key in (pygame.K_UP, pygame.K_DOWN):
            self._recall(-1 if key == pygame.K_UP else 1)
        elif key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            self._scroll = max(0, self._scroll + (self._page if key == pygame.K_PAGEUP else -self._page))
        elif key == pygame.K_HOME:
            self.cursor = 0
        elif key == pygame.K_END:
            self.cursor = len(self.line)
        elif key == pygame.K_LEFT:
            self.cursor = max(0, self.cursor - 1)
        elif key == pygame.K_RIGHT:
            self.cursor = min(len(self.line), self.cursor + 1)
        elif key == pygame.K_DELETE:
            self.line = before + after[1:]
        elif key == pygame.K_BACKSPACE:
            self.line = before[:-1] + after
            self.cursor = len(before[:-1])
        elif key == pygame.K_TAB and self.complete and not hidden:
            prefix = self.complete(before)
            self.line = prefix + after
            self.cursor = len(prefix)
        elif typed == "?" and self.help_text and not hidden:
            self.write(self.help_text(before))
            self._scroll = 0
        elif typed and typed.isprintable():
            self.line = before + typed + after
            self.cursor += len(typed)
        else:
            return False
        return True

    def draw(self, screen: pygame.Surface, bounds: pygame.Rect) -> None:
        area = bounds.clip(screen.get_rect())
        if not area.width or not area.height:
            return
        view = screen.subsurface(area)
        view.fill(BACKGROUND)
        font = self._font
        cell = max(1, font.size("M")[0])
        columns = max(1, (view.get_width() - 8) // cell)
        height = font.get_linesize()
        self._page = max(0, (view.get_height() - 8) // height - 1)
        rows = [line[i:i + columns] for line in self.output for i in range(0, max(1, len(line)), columns)]
        self._scroll = min(self._scroll, max(0, len(rows) - self._page))
        end = len(rows) - self._scroll
        for index, row in enumerate(rows[max(0, end - self._page):end]):
            view.blit(font.render(row, True, TEXT), (4, 4 + index * height))

        prompt = self.prompt()
        hidden = self.hidden_input()
        caret = len(prompt) + (0 if hidden else self.cursor)
        start = max(0, caret - columns + 1)
        visible = (prompt + ("" if hidden else self.line))[start:start + columns]
        y = 4 + self._page * height
        view.blit(font.render(visible, True, TEXT), (4, y))
        x = 4 + (caret - start) * cell
        pygame.draw.line(view, ACCENT, (x, y), (x, y + height - 1))

    def draw_overlay(self, screen: pygame.Surface, font: pygame.font.Font, heading: str) -> None:
        box = screen.get_rect().inflate(-80, -100)
        pygame.draw.rect(screen, SURFACE, box)
        pygame.draw.rect(screen, ACCENT, box, 1)
        title = font.render(f"{heading}     [Esc] Close", True, TEXT)
        screen.blit(title, (box.x + 12, box.y + 8))
        body = box.inflate(-16, -16)
        header = title.get_height() + 6
        body.y += header
        body.height -= header
        self.draw(screen, body)
