"""The program on a terminal of 80 by 24, seen through a terminal emulator."""

import os
import re
import time

import pexpect
import pyte
from driver import printed_lines


class Screen:
    def __init__(self, program: str, *arguments: str, copy=None, **options):
        self.page = pyte.Screen(80, 24)
        self.stream = pyte.Stream(self.page)
        self.raw = ""
        self.card = "Karte {} von 3"
        self.full = "Vollständig."
        # Gets everything the program writes, for a recording.
        self.copy = copy
        self.child = pexpect.spawn(
            program,
            list(arguments),
            encoding="utf-8",
            dimensions=(24, 80),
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

    @property
    def text(self) -> str:
        """The page without the frame, in one line."""
        return " ".join(" ".join(line[25:] for line in self.page.display).split())

    def sees(self, text: str, seconds: float = 30) -> None:
        end = time.monotonic() + seconds
        while text not in self.text:
            assert time.monotonic() < end, "\n".join(self.page.display)
            self.watch(0.05)

    def types(self, text: str, pause: float = 0) -> None:
        for key in text:
            self.child.send(key)
            if pause:
                self.watch(pause)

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
        found = (re.search("│(.*)│", line[25:]) for line in self.page.display)
        return [match[1] for match in found if match]

    @property
    def edge(self) -> int:
        """How wide the box is at its top."""
        return next(line.count("─") for line in self.page.display if "╭" in line)

    @property
    def reversed(self) -> str:
        """The marked characters inside the box."""
        lines = self.page.buffer
        return "".join(
            lines[y][x].data
            for y, line in enumerate(self.page.display)
            if "│" in line[25:]
            for x in range(25, 80)
            if lines[y][x].reverse
        )

    @property
    def under_cursor(self) -> tuple[str, str]:
        """The line and the character where the cursor stands."""
        cursor = self.page.cursor
        assert not cursor.hidden
        line = self.page.display[cursor.y]
        return line[25:], line[cursor.x]
