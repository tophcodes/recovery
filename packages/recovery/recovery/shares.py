"""One share card: how it is laid out, and how its content gets typed.

`split` prints a card and the displays show it with the same lines and groups,
so the reader can compare line by line. No text from here quotes a digit.
"""

import re
import subprocess

from .texts import Texts

HEX = "0123456789abcdef"


def rows(digits: str, group: int, per_line: int) -> list[str]:
    """The digits in lines of `per_line` groups of `group` characters."""
    length = group * per_line
    lines = [digits[at : at + length] for at in range(0, len(digits), length)]
    return [
        " ".join(line[at : at + group] for at in range(0, len(line), group))
        for line in lines
    ]


class Card:
    """A share while it is typed. Holds wrong characters too, to show them.

    The cursor `at` stands in the digits, or in the number while `on_number`.
    """

    def __init__(self, shares: dict, texts: Texts):
        self.label = shares["label"]
        self.expected = shares["digits"]
        self.total = shares["total"]
        self.group = shares["groupLength"]
        self.per_line = shares["groupsPerLine"]
        self.texts = texts
        # Numbers of the other cards.
        self.taken = set()
        self.clear()

    def clear(self) -> None:
        self.number = ""
        self.digits = ""
        self.at = 0
        self.on_number = True
        # How much of the printed label has been typed along.
        self.prefix = ""

    # --- layout

    @property
    def length(self) -> int:
        """Digits in a full line."""
        return self.group * self.per_line

    @property
    def lines(self) -> int:
        """Lines on the printed card."""
        return -(-self.expected // self.length)

    def expected_in(self, line: int) -> int:
        return max(0, min(self.length, self.expected - line * self.length))

    def line(self, number: int) -> str:
        return self.digits[number * self.length : (number + 1) * self.length]

    @property
    def shown_lines(self) -> int:
        """More than printed while there are too many characters."""
        return max(self.lines, len(self.digits) // self.length + 1)

    @property
    def cursor(self) -> tuple[int, int]:
        """Line and place in it, or line -1 for the number."""
        if self.on_number:
            return -1, self.at
        line, place = divmod(self.at, self.length)
        # At the very end the cursor stays behind the last digit.
        if self.at == self.expected and place == 0:
            return line - 1, self.length
        return line, place

    # --- state

    def wrong(self) -> int | None:
        """Where the first character stands that no card has."""
        for at, character in enumerate(self.digits):
            if character not in HEX:
                return at
        return None

    def problem(self) -> str | None:
        """What keeps the card from being complete."""
        texts = self.texts
        wrong = self.wrong()
        if wrong is not None:
            line, place = divmod(wrong, self.length)
            return texts("share_character", line=line + 1, place=place + 1)
        if len(self.digits) > self.expected:
            return texts("share_too_long", count=len(self.digits) - self.expected)
        if not self.number:
            return texts("share_no_number", label=self.label)
        if not 1 <= int(self.number) <= self.total:
            return texts("share_number_range")
        if int(self.number) in self.taken:
            return texts("share_twice", number=int(self.number))
        missing = self.expected - len(self.digits)
        if missing:
            line = len(self.digits) // self.length + 1
            return texts("share_missing", missing=missing, line=line, lines=self.lines)
        return None

    def __str__(self) -> str:
        return f"{int(self.number)}-{self.digits}"

    # --- editing

    def type(self, character: str) -> None:
        character = character.lower()
        if character.isspace():
            return
        if self.on_number:
            if self.label.startswith(self.prefix + character):
                self.prefix += character
            elif character in "0123456789":
                self._type_number(character)
            elif character == "-" and self.number:
                self.on_number, self.at = False, 0
            return
        # The dashes of the first line, also when typed after the number.
        if character == "-":
            return
        if len(self.digits) >= self.expected + self.length:
            return
        # A wide character would push the rest of its line out of place.
        character = character if character.isascii() else "?"
        self.digits = self.digits[: self.at] + character + self.digits[self.at :]
        self.at += 1

    def _type_number(self, character: str) -> None:
        width = len(str(self.total))
        if len(self.number) >= width:
            self.number, self.at = "", 0
        # Some cards print 01 where there are fewer than ten.
        if character == "0" and width == 1:
            return
        self.number = self.number[: self.at] + character + self.number[self.at :]
        self.at += 1
        if len(self.number) == width:
            self.on_number, self.at = False, 0

    def paste(self, text: str) -> None:
        """A whole share replaces everything, a part goes to the cursor."""
        text = text.lower()
        whole = re.search(rf"(?:{re.escape(self.label)}-|^\s*)(\d{{1,2}})-", text)
        if whole:
            rest = text[whole.end() :]
            # The text of the card below the share is no part of it.
            clean = re.match(r"[0-9a-f\s]*", rest)[0]
            if len(re.sub(r"\s", "", clean)) < self.expected:
                clean = rest
            digits = re.sub(r"[\s-]", "", clean)[: self.expected + self.length]
            self.clear()
            self.number = str(int(whole[1]))
            self.digits = "".join(c if c.isascii() else "?" for c in digits)
            self.on_number, self.at = False, len(self.digits)
            return
        for character in text:
            if character.isprintable():
                self.type(character)

    def replace(self, line: int, text: str) -> None:
        """Puts other digits in place of one line."""
        start = line * self.length
        self.digits = self.digits[:start] + text + self.digits[start + self.length :]

    def press(self, key: str) -> None:
        if key == "backspace":
            if self.at:
                self.at -= 1
                self._remove()
            elif not self.on_number:
                self.on_number, self.at = True, len(self.number)
        elif key == "delete":
            self._remove()
        elif key == "left":
            if self.at:
                self.at -= 1
            elif not self.on_number:
                self.on_number, self.at = True, len(self.number)
        elif key == "right":
            text = self.number if self.on_number else self.digits
            if self.at < len(text):
                self.at += 1
            elif self.on_number:
                self.on_number, self.at = False, 0
        elif key in ("up", "down", "home", "end"):
            self._jump(key)

    def _remove(self) -> None:
        if self.on_number:
            self.number = self.number[: self.at] + self.number[self.at + 1 :]
            # An emptied field takes the label again.
            self.prefix = self.prefix if self.number else ""
        else:
            self.digits = self.digits[: self.at] + self.digits[self.at + 1 :]

    def _jump(self, key: str) -> None:
        line, place = self.cursor
        last = len(self.digits)
        if self.on_number:
            if key == "down":
                self.on_number, self.at = False, 0
            elif key != "up":
                self.at = 0 if key == "home" else len(self.number)
        elif key == "up" and line == 0:
            self.on_number, self.at = True, len(self.number)
        elif key == "up":
            self.at = (line - 1) * self.length + min(place, self.length - 1)
        elif key == "down":
            self.at = min(last, (line + 1) * self.length + min(place, self.length - 1))
        elif key == "home":
            self.at = line * self.length
        else:
            # On the last digit of a full line, behind the last one typed.
            self.at = min(last, (line + 1) * self.length - 1)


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
