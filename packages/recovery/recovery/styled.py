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

from .keyboard import Keyboard
from .soot import EYES, Sprites
from .texts import Texts

COLUMNS, LINES = 80, 24
TEXT_AT, TOP = 25, 3
TITLE = 15
PLAIN, BOLD, REVERSE = "", "\x1b[1m", "\x1b[7m"
# Plain, but with the eyes dark on the light body.
SPRITE = "sprite"
WRAP = {"break_long_words": False, "break_on_hyphens": False}


class Page:
    """Characters with their style. Drawing outside of it has no effect."""

    def __init__(self, columns: int, lines: int):
        self.columns, self.lines = columns, lines
        self.cells = [[(" ", PLAIN)] * columns for _ in range(lines)]

    def put(self, x: int, y: int, text: str, style: str = PLAIN) -> None:
        for at, character in enumerate(text, x):
            if 0 <= y < self.lines and 0 <= at < self.columns:
                eye = style == SPRITE and character in EYES
                look = REVERSE if eye else PLAIN if style == SPRITE else style
                self.cells[y][at] = (character, look)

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
    def __init__(
        self,
        keyboard: Keyboard,
        texts: Texts,
        steps: list[str],
        title: str,
        sprites: Sprites | None,
    ):
        self.texts = texts
        self.title = title
        self.sprites = sprites
        self.keyboard = keyboard
        self.steps = steps
        self.current = 0
        self.blocks = []  # (texts, style) or (texts, style, heading)
        self.greeting = ""
        self.busy_text = ""
        self.prompt = []
        self.abort = (texts("key_abort"), texts("do_abort"))
        self.keys = [self.abort]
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
        page.put(1, 0, f" {self.title[:50]} ", REVERSE + BOLD)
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
        room = page.lines - 3 - TOP
        # Three lines per step, or fewer when the guide is long.
        pitch = max(1, min(3, (room - 1) // max(len(self.steps) - 1, 1)))
        y = TOP
        for number, title in enumerate(self.steps, 1):
            title = title if len(title) <= TITLE else title[: TITLE - 1] + "…"
            left = number % 2 or pitch == 1
            x = 2 if left else 5
            if number == self.current:
                page.put(x, y, f"{number:^3}", REVERSE + BOLD)
                page.put(x + 4, y, title, BOLD)
            else:
                mark = "■" if number < self.current else str(number)
                page.put(x, y, f"[{mark}]" if number < 10 else f"{mark:^3}")
                page.put(x + 4, y, title)
            if number < len(self.steps) and pitch > 1:
                bends = ("╲", " ╲") if left else (" ╱", "╱")
                for line in range(1, pitch):
                    bend = bends[line - 1] if pitch == 3 else bends[0].strip()
                    page.put(3 if left else 4, y + line, bend)
            y += pitch

    def _draw_text(self, page: Page) -> None:
        width = min(page.columns - TEXT_AT - 1, 70)
        lines = []
        if self.greeting and self.sprites:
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
        body = self.sprites.picture("carry" if self.busy_text else "wave", self.frame)
        words = textwrap.wrap(self.greeting, width - self.sprites.width - 6, **WRAP)
        inner = max(map(len, words))
        bubble = [f"╭{'─' * (inner + 2)}╮"]
        bubble += [f"│ {line.ljust(inner)} │" for line in words]
        bubble += [f"╰{'─' * (inner + 2)}╯"]
        height = max(len(body), len(bubble))
        above = (height - len(bubble) + 1) // 2
        rows = [""] * above + bubble
        rows += [""] * (height - len(rows))
        # The tail starts at the line of text closest to the middle.
        tail = above + (len(words) + 1) // 2
        rows[tail] = rows[tail][:-1] + "├─"
        body = [*body, *[" " * self.sprites.width] * (height - len(body))]
        return [
            (f"{row.ljust(inner + 6)}{fur}".rjust(width), SPRITE)
            for row, fur in zip(rows, body, strict=True)
        ] + [("", PLAIN)]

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
        self._add([" ".join(sentences)], PLAIN)

    def announce(self, text: str) -> None:
        self._add([text], BOLD)

    def show(self, output: str) -> None:
        self._add(output.splitlines(), PLAIN)

    def warn(self, text: str) -> None:
        self.greeting = ""
        self._add([text], BOLD, self.texts("attention"))

    def problem(self, message: str, advice: str, detail: str = "") -> None:
        self.clear()
        self.blocks.append(([message], BOLD, self.texts("failed")))
        if detail:
            self.blocks.append((detail.splitlines(), PLAIN))
        self._add([self.texts("what_now", advice=advice)], PLAIN)

    def _tick(self) -> None:
        self.frame += 1
        self._draw()

    def _line(self, prompt: str, shown, keys, limit: int = 400) -> str:
        self.keys = [*keys, self.abort]

        def changed(text: str) -> None:
            self.prompt = [(prompt, BOLD), (shown(text), PLAIN)]
            self._draw()

        text = self.keyboard.line(changed, self._tick, limit)
        self.prompt = []
        self.keys = [self.abort]
        return text

    def ask(self, prompt: str) -> str:
        self.keyboard.forget()
        keys = [("Enter", self.texts("do_continue"))]
        return self._line(prompt, lambda text: f"▶ {text}█", keys, 20).strip()

    def secret(self, prompt: str) -> str:
        self.greeting = ""
        texts = self.texts
        keys = [
            ("Enter", texts("do_line")),
            (texts("share_restart"), texts("do_restart")),
        ]

        def shown(text: str) -> str:
            return f"▶ {texts('typed', count=len(text))}"

        return self._line(prompt, shown, keys)

    def _choice(self, allowed: str, prompt: list, keys: list) -> str:
        self.keyboard.forget()
        self.prompt, self.keys = prompt, [*keys, self.abort]
        self._draw()
        while (key := self.keyboard.key(1)) is None or key.lower() not in allowed:
            self._tick()
        self.prompt, self.keys = [], [self.abort]
        return key.lower()

    def confirm(self, question: str) -> bool:
        texts = self.texts
        yes, no = texts("yes"), texts("no")
        keys = [(yes, texts("do_yes")), (no, texts("do_no"))]
        return self._choice(yes + no, [(question, BOLD)], keys) == yes

    def pause(self, text: str = "") -> None:
        self._choice("\r\n", [(text, BOLD)], [("Enter", self.texts("do_continue"))])
        self.clear()

    def choose(self, options: list[str]) -> int:
        self.current = len(self.steps) + 1
        prompt = [(f"{n}  {text}", PLAIN) for n, text in enumerate(options, 1)]
        numbers = "".join(str(n) for n in range(1, len(options) + 1))
        keys = [(f"1-{len(options)}", self.texts("do_choose"))]
        return int(self._choice(numbers, prompt, keys))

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
