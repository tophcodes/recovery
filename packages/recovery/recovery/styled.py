"""The display for a terminal of at least 80 by 24: one fixed page with clock,
the way as a conductor on the left, text on the right and the keys below.

It draws on the terminal's second screen, which keeps no scrollback. A typed
share shows as a number of characters.
"""

import shutil
import sys
import textwrap
import threading
import time
from contextlib import contextmanager

from . import soot
from .keyboard import Keyboard

COLUMNS, LINES = 80, 24
TEXT_AT, TOP = 25, 3
PLAIN, BOLD, REVERSE = "", "\x1b[1m", "\x1b[7m"
WRAP = {"break_long_words": False, "break_on_hyphens": False}


class Page:
    """Characters with their style. Drawing outside of it has no effect."""

    def __init__(self, columns: int, lines: int):
        self.columns, self.lines = columns, lines
        self.cells = [[(" ", PLAIN)] * columns for _ in range(lines)]

    def put(self, x: int, y: int, text: str, style: str = PLAIN) -> None:
        for at, character in enumerate(text, x):
            if 0 <= y < self.lines and 0 <= at < self.columns:
                self.cells[y][at] = (character, style)

    def rows(self) -> list[str]:
        rows = []
        for cells in self.cells:
            row, current = "", PLAIN
            for character, style in cells:
                if style != current:
                    row += "\x1b[0m" + style
                    current = style
                row += character
            rows.append(row + "\x1b[0m")
        return rows


class Styled:
    def __init__(self, keyboard: Keyboard, steps: list[str]):
        self.keyboard = keyboard
        self.steps = steps
        self.current = 0
        self.blocks = []  # (texts, style) or (texts, style, heading)
        self.greeting = ""
        self.busy_text = ""
        self.prompt = []
        self.keys = [("Strg+C", "abbrechen")]
        self.frame = 0
        self.drawn = []
        # Second screen, no cursor.
        sys.stdout.write("\x1b[?1049h\x1b[?25l\x1b[2J")

    def close(self) -> None:
        sys.stdout.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        sys.stdout.flush()

    # --- drawing

    def _draw(self) -> None:
        size = shutil.get_terminal_size()
        page = Page(max(size.columns, COLUMNS), max(size.lines, LINES))
        now = time.localtime()
        zone = time.strftime("%z", now)
        clock = f"{time.strftime('%H:%M:%S', now)}  UTC{zone[:3]}:{zone[3:]}"
        page.put(1, 0, " RECOVERY SYSTEM ", REVERSE + BOLD)
        page.put(page.columns - len(clock) - 1, 0, clock)
        page.put(0, 1, "━" * page.columns)
        self._draw_way(page)
        self._draw_text(page)
        page.put(0, page.lines - 2, "━" * page.columns)
        x = 1
        for key, meaning in self.keys:
            page.put(x, page.lines - 1, f" {key} ", REVERSE)
            page.put(x + len(key) + 3, page.lines - 1, meaning)
            x += len(key) + len(meaning) + 6
        rows = page.rows()
        if len(rows) != len(self.drawn):
            self.drawn = [None] * len(rows)
        changed = [
            f"\x1b[{y + 1};1H{row}"
            for y, row in enumerate(rows)
            if row != self.drawn[y] and y < size.lines
        ]
        self.drawn = rows
        sys.stdout.write("".join(changed))
        sys.stdout.flush()

    def _draw_way(self, page: Page) -> None:
        """Like the conductor on the printed cards: it changes sides per step."""
        y = TOP
        for number, title in enumerate(self.steps, 1):
            x = 2 if number % 2 else 5
            if number == self.current:
                page.put(x, y, f" {number} ", REVERSE + BOLD)
                page.put(x + 4, y, title, BOLD)
            else:
                page.put(x, y, "[■]" if number < self.current else f"[{number}]")
                page.put(x + 4, y, title)
            if number < len(self.steps):
                bends = ("╲", " ╲") if number % 2 else (" ╱", "╱")
                page.put(3 if number % 2 else 4, y + 1, bends[0])
                page.put(3 if number % 2 else 4, y + 2, bends[1])
            y += 3

    def _draw_text(self, page: Page) -> None:
        width = min(page.columns - TEXT_AT - 1, 70)
        lines = []
        if self.greeting:
            lines += self._greeting_lines(width)
        for texts, style, *heading in self.blocks:
            for text in heading:
                head = f"▞▞▞ {text} "
                lines.append((head + "▞" * (width - len(head)), BOLD))
            for text in texts:
                wrapped = textwrap.wrap(text, width, **WRAP) or [""]
                lines += [(line, style) for line in wrapped]
            lines.append(("", PLAIN))
        for text, style in self.prompt:
            wrapped = textwrap.wrap(text, width, drop_whitespace=False, **WRAP)
            lines += [(line, style) for line in wrapped or [""]]
        room = page.lines - 2 - TOP
        # The newest lines matter most.
        for y, (line, style) in enumerate(lines[-room:], TOP):
            page.put(TEXT_AT, y, line, style)

    def _greeting_lines(self, width: int) -> list:
        """A speech bubble with its tail towards the sprite on its right."""
        words = textwrap.wrap(self.greeting, width - soot.WIDTH - 7)
        inner = max(map(len, words))
        bubble = [f"╭{'─' * (inner + 2)}╮"]
        bubble += [f"│ {line.ljust(inner)} │" for line in words]
        bubble += [f"╰{'─' * (inner + 2)}╯"]
        above = (soot.HEIGHT - len(bubble) + 1) // 2
        rows = [""] * above + bubble
        rows += [""] * (soot.HEIGHT - len(rows))
        rows[3] = rows[3][:-1] + "├─" if rows[3].startswith("│") else rows[3]
        pose = "carry" if self.busy_text else "wave"
        body = soot.sprite(7, pose, self.frame)
        joined = [
            (f"{row.ljust(inner + 7)}{fur}".rjust(width), PLAIN)
            for row, fur in zip(rows, body, strict=True)
        ]
        return [*joined, ("", PLAIN)]

    # --- the methods every display has

    def step(self, number: int) -> None:
        self.current = number
        self.greeting = ""
        self._draw()

    def clear(self) -> None:
        self.blocks = []
        self.greeting = ""

    def greet(self, text: str) -> None:
        self.greeting = text

    def _add(self, *block) -> None:
        self.blocks.append(block)
        self._draw()

    def say(self, *sentences: str) -> None:
        text = " ".join(sentences)
        self._add([text], BOLD if text.startswith("DER TRESOR IST OFFEN") else PLAIN)

    def warn(self, text: str) -> None:
        self.greeting = ""
        self._add([text], BOLD, "ACHTUNG")

    def problem(self, message: str, advice: str, detail: str = "") -> None:
        self.clear()
        self.blocks.append(([message], BOLD, "DAS HAT NICHT GEKLAPPT"))
        if detail:
            self.blocks.append((detail.splitlines(), PLAIN))
        self._add([f"Was jetzt? {advice}"], PLAIN)

    def _tick(self) -> None:
        self.frame += 1
        self._draw()

    def _line(self, prompt: str, shown, keys, limit: int = 400) -> str:
        self.keys = [*keys, ("Strg+C", "abbrechen")]

        def changed(text: str) -> None:
            self.prompt = [(prompt, BOLD), (shown(text), PLAIN)]
            self._draw()

        text = self.keyboard.line(changed, self._tick, limit)
        self.prompt = []
        self.keys = [("Strg+C", "abbrechen")]
        return text

    def ask(self, prompt: str) -> str:
        self.keyboard.forget()
        keys = [("Enter", "weiter")]
        return self._line(prompt, lambda text: f"▶ {text}█", keys, 20).strip()

    def secret(self, prompt: str) -> str:
        self.greeting = ""
        keys = [("Enter", "Zeile fertig"), ("neu", "Karte von vorn")]
        shown = "▶ {} Zeichen in dieser Zeile getippt".format
        return self._line(prompt, lambda text: shown(len(text)), keys)

    def _choice(self, allowed: str, prompt: list, keys: list) -> str:
        self.keyboard.forget()
        self.prompt, self.keys = prompt, [*keys, ("Strg+C", "abbrechen")]
        self._draw()
        while (key := self.keyboard.key(1)) is None or key.lower() not in allowed:
            self._tick()
        self.prompt, self.keys = [], [("Strg+C", "abbrechen")]
        return key.lower()

    def confirm(self, question: str) -> bool:
        keys = [("j", "ja"), ("n", "nein")]
        return self._choice("jn", [(question, BOLD)], keys) == "j"

    def pause(self, text: str = "") -> None:
        self._choice("\r\n", [(text, BOLD)], [("Enter", "weiter")])
        self.clear()

    def choose(self, options: list[str]) -> int:
        self.current = len(self.steps) + 1
        prompt = [(f"{n}  {text}", PLAIN) for n, text in enumerate(options, 1)]
        numbers = "".join(str(n) for n in range(1, len(options) + 1))
        return int(self._choice(numbers, prompt, [(f"1-{len(options)}", "wählen")]))

    @contextmanager
    def busy(self, text: str, joke: str = ""):
        """A sprite carries things while the work goes on."""
        done, share = threading.Event(), 0.0
        self.greeting, self.busy_text = joke, text

        def progress(value: float) -> None:
            nonlocal share
            share = value

        def animate() -> None:
            while not done.wait(0.25):
                self.frame += 1
                bar = "█" * int(share * 30)
                self.prompt = [
                    (f"{text} {'.' * (self.frame % 4)}", BOLD),
                    (f"{bar:░<30} {int(share * 100)} %" if share else "", PLAIN),
                ]
                self._draw()

        worker = threading.Thread(target=animate)
        worker.start()
        try:
            yield progress
        finally:
            done.set()
            worker.join()
            self.prompt, self.greeting, self.busy_text = [], "", ""
