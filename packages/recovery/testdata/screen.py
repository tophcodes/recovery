"""The program on a terminal, seen through a terminal emulator."""

import os
import re
import time

import pexpect
import pyte
from driver import printed_lines

FRAME = str.maketrans(dict.fromkeys("┏━┓┃┗┛╭─╮│╰╯", " "))
# The left tile of 80 columns, without its border.
MAIN = slice(1, 57)


class Screen:
    def __init__(
        self, program: str, *arguments: str, copy=None, size=(80, 24), **options
    ):
        self.page = pyte.Screen(*size)
        self.stream = pyte.Stream(self.page)
        self.raw = ""
        self.card = "Karte {} von 3"
        self.full = "Vollständig"
        # Gets everything the program writes, for a recording.
        self.copy = copy
        self.child = pexpect.spawn(
            program,
            list(arguments),
            encoding="utf-8",
            dimensions=size[::-1],
            env=os.environ
            | {"LC_ALL": "C.UTF-8", "TERM": "xterm-256color", "TZ": "UTC"}
            | options,
        )
        self.child.delaybeforesend = None

    def watch(self, seconds: float) -> None:
        end = time.monotonic() + seconds
        while (left := end - time.monotonic()) > 0:
            try:
                text = self.child.read_nonblocking(65536, min(left, 0.1))
            except pexpect.TIMEOUT:
                continue
            except pexpect.EOF:
                return
            self.raw += text
            self.stream.feed(text)
            if self.copy:
                self.copy.write(text)
                self.copy.flush()

    def resize(self, columns: int, lines: int) -> None:
        self.page.resize(lines, columns)
        # An empty page, so that nothing old counts as the new picture.
        self.page.erase_in_display(2)
        self.child.setwinsize(lines, columns)

    def words(self, part: slice = MAIN) -> str:
        """These columns without the borders of the tiles, in one line."""
        lines = (line[part].translate(FRAME) for line in self.page.display)
        return " ".join(" ".join(lines).split())

    @property
    def text(self) -> str:
        """The left tile, the right one of a room or the list, the whole page."""
        parts = MAIN, slice(58, None), slice(38, None), slice(None)
        return " | ".join(map(self.words, parts))

    def sees(self, text: str, seconds: float = 30) -> None:
        end = time.monotonic() + seconds
        while text not in self.text:
            assert time.monotonic() < end, "\n".join(self.page.display)
            self.watch(0.05)
        # The rest of the same picture may still be on its way.
        self.watch(0.05)

    def redrawn(self) -> None:
        """Waits for the first picture after a change of the size."""
        end = time.monotonic() + 30
        while not self.page.display[-1].strip():
            assert time.monotonic() < end, "\n".join(self.page.display)
            self.watch(0.05)
        self.watch(0.3)

    def types(self, text: str, pause: float = 0) -> None:
        for key in text:
            self.child.send(key)
            if pause:
                self.watch(pause)

    def shows_soon(self, scenario: str) -> bool:
        """Whether the preview beside the list is about this one."""
        end = time.monotonic() + 1.5
        while scenario not in self.words(slice(40, None)):
            if time.monotonic() > end:
                return False
            self.watch(0.05)
        return True

    def begins(self, scenario: str = "Alles weg", motion: bool = False) -> None:
        """From the start screen into the first room of a scenario."""
        self.watch(0.1)
        while "UTC" not in self.text:
            self.watch(0.05)
        if not motion:
            self.types("m")
        self.types("\r")
        while not self.shows_soon(scenario):
            self.types("\x1b[B")
        self.types("\r")
        self.sees("Wohin?" if "Hilfe" in self.text else "Where to?")

    def pastes(self, text: str) -> None:
        """As a terminal does it that was asked to mark pasted text."""
        assert "\x1b[?2004h" in self.raw
        self.child.send(f"\x1b[200~{text}\x1b[201~")

    def types_share(self, position: int, share: str, pause: float = 0) -> None:
        self.sees(self.card.format(position))
        for line in printed_lines(share):
            self.types(line, pause)
        self.sees(self.full)
        self.types("\r")

    @property
    def box(self) -> list[str]:
        """The lines inside the box."""
        found = (re.search("│(.*)│", line[MAIN]) for line in self.page.display)
        return [match[1] for match in found if match]

    @property
    def edge(self) -> int:
        """How wide the box is at its top."""
        return next(
            p.count("─") for line in self.page.display if "╭" in (p := line[MAIN])
        )

    @property
    def reversed(self) -> str:
        """The marked characters inside the box."""
        lines = self.page.buffer
        return "".join(
            lines[y][x].data
            for y, line in enumerate(self.page.display)
            if "│" in line[MAIN]
            for x in range(80)[MAIN]
            if lines[y][x].reverse
        )

    @property
    def under_cursor(self) -> tuple[str, str]:
        """The line and the character where the cursor stands."""
        cursor = self.page.cursor
        assert not cursor.hidden
        line = self.page.display[cursor.y]
        return line[MAIN], line[cursor.x]
