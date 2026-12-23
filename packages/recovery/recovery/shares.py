"""One share card: how it is laid out, and how its content gets typed.

`split` prints a card and the displays show it with the same lines and groups,
so the reader can compare line by line. No text from here quotes a digit.
"""

import re
import subprocess

from .texts import Texts

HEX = "0123456789abcdef"


# x^8 + x^5 + x^3 + x^2 + x + 1. With a constant term it finds every error
# within eight neighbouring bits: a wrong digit, two swapped neighbours, and a
# line that moved to another place or card.
POLYNOMIAL = 0x12F
CHECK = 2


def check(number: int, line: int, digits: str) -> str:
    """The check characters of a line. Cards and lines count from 1."""
    rest = 0
    for digit in f"{number:02x}{line:02x}{digits}":
        rest ^= int(digit, 16) << 4
        for _ in range(4):
            rest <<= 1
            if rest & 0x100:
                rest ^= POLYNOMIAL
    return f"{rest:02x}"


class Card:
    """A share while it is typed. Holds wrong characters too, to show them.

    `typed` has the lines of the card one after the other, each with its check
    characters if the card has them. The cursor `at` stands in it, or in the
    number while `on_number`.
    """

    def __init__(self, shares: dict, texts: Texts):
        self.layout = shares
        self.label = shares["label"]
        self.total = shares["total"]
        self.group = shares["groupLength"]
        self.per_line = shares["groupsPerLine"]
        self.texts = texts
        # Numbers of the other cards.
        self.taken = set()
        self.clear()

    def clear(self) -> None:
        self.number = ""
        self.typed = ""
        self.at = 0
        self.on_number = True
        # How much of the printed label has been typed along.
        self.prefix = ""
        # A bare share that gets pasted has no check characters.
        self.checked = self.layout["checkCharacters"]

    # --- layout

    @property
    def length(self) -> int:
        """Digits in a full line."""
        return self.group * self.per_line

    @property
    def width(self) -> int:
        """Characters to type in a full line."""
        return self.length + CHECK * self.checked

    @property
    def lines(self) -> int:
        """Lines on the printed card."""
        return -(-self.layout["digits"] // self.length)

    @property
    def expected(self) -> int:
        """Characters to type below the number."""
        return self.layout["digits"] + CHECK * self.checked * self.lines

    @property
    def columns(self) -> int:
        """How wide a line is, with everything that sets characters apart."""
        return self.length + self.per_line - 1 + (CHECK + 3) * self.checked

    def digits_in(self, line: int) -> int:
        left = self.layout["digits"] - line * self.length
        return max(0, min(self.length, left))

    def expected_in(self, line: int) -> int:
        digits = self.digits_in(line)
        return digits + CHECK * self.checked if digits else 0

    def line(self, number: int) -> str:
        """What is typed in a line. The one after the last has the surplus."""
        end = min((number + 1) * self.width, self.expected)
        return self.typed[number * self.width : end] or (
            self.typed[self.expected :] if number == self.lines else ""
        )

    @property
    def shown_lines(self) -> int:
        """One more than printed while there are too many characters."""
        return self.lines + (len(self.typed) > self.expected)

    def column(self, line: int, place: int) -> int:
        """Where a character of the line stands."""
        digits = self.digits_in(line)
        if self.checked and digits and place >= digits:
            return self.columns - CHECK + place - digits
        return place + min(place // self.group, self.per_line - 1)

    def row(self, line: int) -> str:
        """A line as printed. The check characters stand below each other."""
        cells = [" "] * (self.columns + CHECK)
        if self.checked and line < self.lines:
            cells[self.columns - CHECK - 2] = "="
        for place, character in enumerate(self.line(line)):
            cells[self.column(line, place)] = character
        return "".join(cells[: self.columns])

    @property
    def cursor(self) -> tuple[int, int]:
        """Line and place in it, or line -1 for the number."""
        if self.on_number:
            return -1, self.at
        if len(self.typed) > self.expected <= self.at:
            return self.lines, self.at - self.expected
        # At the very end the cursor stays behind the last character.
        line = min(self.at // self.width, self.lines - 1)
        return line, self.at - line * self.width

    # --- state

    def wrong(self) -> int | None:
        """Where the first character stands that no card has."""
        for at, character in enumerate(self.typed):
            if character not in HEX:
                return at
        return None

    def bad_lines(self) -> list[int]:
        """The full lines that do not match their check characters."""
        if not self.checked or not self.number:
            return []
        bad = []
        for at in range(self.lines):
            text = self.line(at)
            full = len(text) == self.expected_in(at)
            if full and all(character in HEX for character in text):
                digits, found = text[:-CHECK], text[-CHECK:]
                if check(int(self.number), at + 1, digits) != found:
                    bad.append(at)
        return bad

    def problem(self) -> str | None:
        """What keeps the card from being complete."""
        texts = self.texts
        wrong = self.wrong()
        if wrong is not None:
            line, place = divmod(wrong, self.width)
            return texts("share_character", line=line + 1, place=place + 1)
        if not self.number:
            return texts("share_no_number", label=self.label)
        number = int(self.number)
        if not 1 <= number <= self.total:
            return texts("share_number_range")
        if number in self.taken:
            return texts("share_twice", number=number)
        bad = self.bad_lines()
        if bad:
            line = bad[0] + 1
            # Without one line that matches, the number may be the mistake.
            if len(bad) >= min(len(self.typed) // self.width, self.lines - 1):
                return texts("share_line_or_number", line=line, number=number)
            return texts("share_line_wrong", line=line)
        if len(self.typed) > self.expected:
            return texts("share_too_long", count=len(self.typed) - self.expected)
        missing = self.expected - len(self.typed)
        if missing:
            line = len(self.typed) // self.width + 1
            return texts("share_missing", missing=missing, line=line, lines=self.lines)
        return None

    def __str__(self) -> str:
        """The share for ssss, which knows no check characters."""
        lines = (self.line(at)[: self.digits_in(at)] for at in range(self.lines))
        return f"{int(self.number)}-{''.join(lines)}"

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
        # What sets the check characters apart, and the dash after the number.
        if character in "=-":
            return
        if len(self.typed) >= self.expected + self.width:
            return
        # A wide character would push the rest of its line out of place.
        character = character if character.isascii() else "?"
        self.typed = self.typed[: self.at] + character + self.typed[self.at :]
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
        text = text.lower().replace("\r\n", "\n").replace("\r", "\n")
        whole = re.search(rf"(?:{re.escape(self.label)}-|^\s*)(\d{{1,2}})-", text)
        if not whole:
            for character in text:
                if character.isprintable():
                    self.type(character)
            return
        self.clear()
        self.number = str(int(whole[1]))
        # A card has more text below an empty line.
        rest = re.split(r"\n\s*\n", text[whole.end() :].strip())[0]
        clean = re.sub(r"[\s=-]", "", re.match(r"[0-9a-f\s=]*", rest)[0])
        digits = self.layout["digits"]
        full = digits + CHECK * self.lines
        # Below that, something is wrong or missing, and all of it stays.
        if len(clean) < (full if "=" in rest else digits):
            clean = re.sub(r"[\s=-]", "", rest)
        if "=" in rest or len(clean) >= full:
            self.checked = True
        elif len(clean) >= digits:
            self.checked = False
        clean = clean[: self.expected + self.width]
        self.typed = "".join(c if c.isascii() else "?" for c in clean)
        self.on_number, self.at = False, len(self.typed)

    def replace(self, line: int, text: str) -> None:
        """Puts other characters in place of one line."""
        start = line * self.width
        end = start + self.expected_in(line)
        self.typed = self.typed[:start] + text + self.typed[end:]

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
            text = self.number if self.on_number else self.typed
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
            self.typed = self.typed[: self.at] + self.typed[self.at + 1 :]

    def _jump(self, key: str) -> None:
        line, place = self.cursor
        last = len(self.typed)
        if self.on_number:
            if key == "down":
                self.on_number, self.at = False, 0
            elif key != "up":
                self.at = 0 if key == "home" else len(self.number)
        elif key == "up" and line == 0:
            self.on_number, self.at = True, len(self.number)
        elif key == "up":
            self.at = self._start(line - 1) + min(place, self.expected_in(line - 1) - 1)
        elif key == "down":
            self.at = min(last, self._start(line + 1) + min(place, self.width - 1))
        elif key == "home":
            self.at = self._start(line)
        elif line == self.lines:
            self.at = last
        else:
            # On the last character of a full line, behind the last one typed.
            self.at = min(last, self._start(line + 1) - (line < self.lines - 1))

    def _start(self, line: int) -> int:
        return min(line * self.width, self.expected)


def printed(shares: dict, share: str) -> list[str]:
    """The lines of a card: label and number, then the digits."""
    label, digits = share.rsplit("-", 1)
    card = Card(shares, None)
    card.number = label.rsplit("-", 1)[1]
    for at in range(card.lines):
        part = digits[at * card.length : (at + 1) * card.length]
        card.typed += part
        if card.checked:
            card.typed += check(int(card.number), at + 1, part)
    return [f"{label}-", *(card.row(at).rstrip() for at in range(card.lines))]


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
