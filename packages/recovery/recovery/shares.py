"""Reading one share, line by line as it is printed on its card."""

import re
import subprocess

from .texts import Texts


class ShareError(Exception):
    """The line cannot belong to a share. The text never quotes the line."""


class Share:
    """Collects the lines of one card until all digits are there."""

    def __init__(self, label: str, digits: int, texts: Texts):
        self.label = label
        self.expected = digits
        self.texts = texts
        self.number = None
        self.digits = ""

    @property
    def missing(self) -> int:
        return self.expected - len(self.digits)

    @property
    def complete(self) -> bool:
        return self.number is not None and self.missing == 0

    def add(self, line: str) -> None:
        line = re.sub(r"\s", "", line).lower()
        number = self.number
        if number is None:
            start = re.match(rf"(?:{re.escape(self.label)}-)?0?([1-9][0-9]?)-", line)
            if not start:
                raise ShareError(self.texts("share_first_line", label=self.label))
            number = int(start[1])
            line = line[start.end() :]
        wrong = re.search(r"[^0-9a-f]", line)
        if wrong:
            raise ShareError(self.texts("share_character", place=wrong.start() + 1))
        if len(line) > self.missing:
            raise ShareError(
                self.texts("share_too_long", count=len(line) - self.missing)
            )
        self.number = number
        self.digits += line

    def __str__(self) -> str:
        return f"{self.number}-{self.digits}"


def combine(shares: list[str]) -> str | None:
    """The key, or None. The shares go through a pipe and into no file."""
    done = subprocess.run(
        ["ssss-combine", "-t", str(len(shares)), "-q"],
        check=False,
        input="".join(share + "\n" for share in shares).encode(),
        capture_output=True,
    )
    lines = done.stdout.decode("ascii", "replace").strip().splitlines()
    if lines and re.fullmatch(r"AGE-SECRET-KEY-[0-9A-Z-]+", lines[-1]):
        return lines[-1]
    return None
