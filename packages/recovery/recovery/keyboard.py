"""Typed input without the terminal's own echo.

The echo is off for the whole run. The terminal prints pasted text the moment
it arrives, so switching the echo off per question would show a share that is
pasted between two questions.
"""

import codecs
import os
import select
import sys
import termios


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

    def key(self, timeout: float | None = None) -> str | None:
        """The next key, or None when the time is up."""
        while not self.waiting:
            if not select.select([self.fd], [], [], timeout)[0]:
                return None
            data = os.read(self.fd, 4096)
            if not data or data == b"\x04":
                raise KeyboardInterrupt
            if data.startswith(b"\x1b"):
                continue
            self.waiting = self.decoder.decode(data)
        key, self.waiting = self.waiting[0], self.waiting[1:]
        return key

    def line(self, changed, tick=None, limit: int = 400) -> str:
        """One line. `changed` gets the text after every key, `tick` runs each second."""
        text = ""
        changed(text)
        while True:
            key = self.key(1 if tick else None)
            if key is None:
                tick()
                continue
            if key in "\r\n":
                return text
            if key in "\x7f\x08":
                text = text[:-1]
            elif key == "\x15":
                text = ""
            elif key.isprintable() and len(text) < limit:
                text += key
            changed(text)
