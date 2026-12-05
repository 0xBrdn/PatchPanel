import re
from collections import deque
from collections.abc import Callable

import pygame

from patchpanel.ui.theme import ACCENT, BACKGROUND, SURFACE, TEXT


SGR = re.compile(r"\x1b\[([0-9;]*)m")
COLORS = ("#303030", "#cc5555", "#55bb77", "#ddbb55", "#6688cc", "#bb77bb", "#55bbbb", "#dddddd",
          "#888888", "#ff7777", "#88ee99", "#ffee88", "#99bbff", "#ee99ee", "#88eeee", "#ffffff")


def clipboard_text() -> str:
    try:
        if not pygame.scrap.get_init():
            pygame.scrap.init()
        data = pygame.scrap.get(pygame.SCRAP_TEXT) or b""
    except pygame.error:
        return ""
    return data.rstrip(b"\0").decode("utf-8", errors="replace")


class Terminal:
    def __init__(
        self, execute: Callable[[str], str | None], prompt: Callable[[], str], *,
        complete: Callable[[str], str] | None = None,
        hidden_input: Callable[[], bool] = lambda: False,
        help_text: Callable[[str], str] | None = None,
    ):
        self.search: str | None = None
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
        shortcut = getattr(event, "mod", 0) & (pygame.KMOD_CTRL | pygame.KMOD_META)
        if shortcut and key == pygame.K_f and not hidden:
            self.search = "" if self.search is None else None
            self._scroll = 0
            return True
        if shortcut and key == pygame.K_v:
            typed = " ".join(clipboard_text().splitlines()).expandtabs(4)
            typed = "".join(char for char in typed if char.isprintable())
            if self.search is not None:
                self.search += typed
            else:
                self.line = before + typed + after
                self.cursor += len(typed)
            return True
        if self.search is not None and key not in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            if key in (pygame.K_RETURN, pygame.K_ESCAPE):
                self.search = None
            elif key == pygame.K_BACKSPACE:
                self.search = self.search[:-1]
            elif typed.isprintable():
                self.search += typed
            self._scroll = 0
            return True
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
        rows = []
        color = TEXT
        for line in self.output:
            visible_line = SGR.sub("", line)
            include = not self.search or self.search.casefold() in visible_line.casefold()
            chunks = SGR.split(line)
            row = []
            used = 0
            for i, chunk in enumerate(chunks):
                if i % 2:
                    for code in chunk.split(";"):
                        if code in ("", "0", "39"):
                            color = TEXT
                        elif code in map(str, range(30, 38)):
                            color = pygame.Color(COLORS[int(code) - 30])
                        elif code in map(str, range(90, 98)):
                            color = pygame.Color(COLORS[int(code) - 82])
                elif include:
                    while chunk:
                        if used == columns:
                            rows.append(row)
                            row, used = [], 0
                        part = chunk[:columns - used]
                        row.append((part, color))
                        used += len(part)
                        chunk = chunk[len(part):]
            if include:
                rows.append(row)
        self._scroll = min(self._scroll, max(0, len(rows) - self._page))
        end = len(rows) - self._scroll
        for index, row in enumerate(rows[max(0, end - self._page):end]):
            x = 4
            for part, ink in row:
                view.blit(font.render(part, True, ink), (x, 4 + index * height))
                x += len(part) * cell

        prompt = self.prompt() if self.search is None else "Find: "
        value = self.search if self.search is not None else ("" if self.hidden_input() else self.line)
        cursor = min(self.cursor, len(value)) if self.search is None else len(value)
        caret = len(prompt) + cursor
        start = max(0, caret - columns + 1)
        visible = (prompt + value)[start:start + columns]
        y = 4 + self._page * height
        view.blit(font.render(visible, True, TEXT), (4, y))
        x = 4 + (caret - start) * cell
        pygame.draw.line(view, ACCENT, (x, y), (x, y + height - 1))

    def draw_overlay(self, screen: pygame.Surface, font: pygame.font.Font, heading: str) -> None:
        box = screen.get_rect().inflate(-80, -100)
        pygame.draw.rect(screen, SURFACE, box)
        pygame.draw.rect(screen, ACCENT, box, 1)
        title = font.render(f"{heading}     [Ctrl+F] Find   [Ctrl+V] Paste   [Tab] Complete   [Esc] Close", True, TEXT)
        screen.blit(title, (box.x + 12, box.y + 8))
        body = box.inflate(-16, -16)
        header = title.get_height() + 6
        body.y += header
        body.height -= header
        self.draw(screen, body)
