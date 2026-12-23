"""Keys from the terminal, without its own echo.

The echo is off for the whole run. The terminal prints pasted text the moment
it arrives, so switching the echo off per question would show a share that is
pasted between two questions.
"""

import codecs
import os
import re
import select
import sys
import termios

NAMES = (
    {"A": "up", "B": "down", "C": "right", "D": "left", "H": "home", "F": "end"}
    | {"1~": "home", "7~": "home", "4~": "end", "8~": "end", "3~": "delete"}
    | {"200~": "paste"}
)
CONTROLS = {"\x7f": "backspace", "\x08": "backspace", "\r": "enter", "\n": "enter"}
SEQUENCE = re.compile(r"\x1b(?:\[([0-9;?]*[ -/]*[@-~])|O(.))")
PASTE_END = "\x1b[201~"


class Paste(str):
    """Text that the terminal marked as pasted in one piece."""


class Keyboard:
    def __enter__(self):
        self.fd = sys.stdin.fileno()
        self.before = termios.tcgetattr(self.fd)
        mode = termios.tcgetattr(self.fd)
        mode[3] &= ~(termios.ECHO | termios.ICANON)
        # A suspended program would leave the shell without echo.
        mode[6][termios.VSUSP] = b"\0"
        termios.tcsetattr(self.fd, termios.TCSANOW, mode)
        self.decoder = codecs.getincrementaldecoder("utf-8")("replace")
        self.waiting = ""
        return self

    def __exit__(self, *_):
        termios.tcsetattr(self.fd, termios.TCSAFLUSH, self.before)

    def forget(self) -> None:
        """Drops typed keys that nobody has read yet."""
        termios.tcflush(self.fd, termios.TCIFLUSH)
        self.waiting = ""

    def _read(self, timeout: float | None) -> bool:
        if not select.select([self.fd], [], [], timeout)[0]:
            return False
        data = os.read(self.fd, 4096)
        if not data or data == b"\x04":
            raise KeyboardInterrupt
        self.waiting += self.decoder.decode(data)
        return True

    def key(self, timeout: float | None = None) -> str | None:
        """A character, the name of a key, a Paste, or None when time is up."""
        while True:
            while not self.waiting:
                if not self._read(timeout):
                    return None
            if self.waiting[0] != "\x1b":
                key, self.waiting = self.waiting[0], self.waiting[1:]
                return CONTROLS.get(key, key)
            found = SEQUENCE.match(self.waiting)
            if not found:
                # The rest of a sequence follows at once, or it was Escape.
                if not self._read(0.05):
                    self.waiting = self.waiting[1:]
                continue
            self.waiting = self.waiting[found.end() :]
            name = NAMES.get(found[1] or found[2])
            if name == "paste":
                return self._paste()
            if name:
                return name

    def _paste(self) -> Paste:
        while PASTE_END not in self.waiting:
            if not self._read(2):
                break
        text, _, self.waiting = self.waiting.partition(PASTE_END)
        return Paste(text)

    def line(self, changed, tick=None, limit: int = 400) -> str:
        """One line. `changed` gets the text after every key, `tick` runs each second."""
        text = ""
        changed(text)
        while True:
            key = self.key(1 if tick else None)
            if key is None:
                tick()
                continue
            if key == "enter":
                return text
            if key == "backspace":
                text = text[:-1]
            elif key == "\x15":
                text = ""
            elif isinstance(key, Paste) or len(key) == 1:
                text += "".join(c for c in key if c.isprintable())
                text = text[:limit]
            changed(text)
