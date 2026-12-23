"""A page of characters with styles, and what the screens are put together from:
tiles with borders and gaps, wrapped text, light and sprites."""

import math
import textwrap

from .soot import EDGE, FUR, HEIGHT, WIDTH, Sprites

PLAIN, BOLD, REVERSE = "", "\x1b[1m", "\x1b[7m"
# Still visible when the cursor inverts the character once more.
WRONG = "\x1b[1;4;7m"
WRAP = {"break_long_words": False, "break_on_hyphens": False}
SHADES = " ░▒▓"
# Corners and edges of a tile. The one that takes the keys has thick lines.
THIN, THICK = "╭─╮│╰╯", "┏━┓┃┗┛"


def wrap(text: str, width: int, indent: int = 0) -> list[str]:
    """Lines of at most `width`. All but the first one start with the indent."""
    later = " " * indent
    return textwrap.wrap(text, max(width, 1), subsequent_indent=later, **WRAP) or [""]


class Page:
    """Characters with their style. Drawing outside of it has no effect."""

    def __init__(self, columns: int, lines: int):
        self.columns, self.lines = columns, lines
        self.cells = [[(" ", PLAIN)] * columns for _ in range(lines)]

    def put(self, x: int, y: int, text: str, style: str = PLAIN) -> None:
        if not 0 <= y < self.lines:
            return
        row = self.cells[y]
        for at, character in enumerate(text, x):
            if 0 <= at < self.columns:
                row[at] = (character, style)

    def rows(self) -> list[str]:
        rows = []
        for cells in self.cells:
            parts, current = [], PLAIN
            for character, style in cells:
                if style != current:
                    parts.append("\x1b[0m" + style)
                    current = style
                parts.append(character)
            rows.append("".join(parts) + "\x1b[0m")
        return rows

    def tile(self, x, y, width, height, live=False, title="", more=False) -> None:
        """An empty tile. `more` says that its text goes on below."""
        left, flat, right, side, low, end = THICK if live else THIN
        style = BOLD if live else PLAIN
        head = f"{flat} {title} " if title else ""
        self.put(x, y, left + (head + flat * width)[: width - 2] + right, style)
        for row in range(y + 1, y + height - 1):
            self.put(x, row, side + " " * (width - 2) + side, style)
        foot = flat * (width - 2)
        if more:
            foot = foot[:-6] + " ▼ " + flat * 3
        self.put(x, y + height - 1, low + foot + end, style)

    def light(self, x, y, width, height, core=1.12, fade=14) -> None:
        """Bright in the middle, darker towards the corners."""
        for row in range(height):
            dy = (row + 0.5) / height * 2 - 1
            for column in range(width):
                far = math.hypot((column + 0.5) / width * 2 - 1, dy) - core
                if far < 0:
                    self.put(x + column, y + row, " ", REVERSE)
                elif far * fade < 3:
                    self.put(x + column, y + row, SHADES[3 - int(far * fade)])

    def sprite(self, x, y, picture: list) -> None:
        for row, line in enumerate(picture):
            for column, cell in enumerate(line):
                if cell:
                    character, kind = cell
                    style = REVERSE if kind == EDGE else BOLD if kind != FUR else PLAIN
                    self.put(x + column, y + row, character, style)

    def stage(self, x, y, width, height, sprites: Sprites, look, seed, frame) -> None:
        """A lit box with a sprite in its middle."""
        self.light(x, y, width, height)
        picture = sprites.picture(look, seed, width, height, frame)
        shift = 0
        if look["pose"] == "carry" and frame >= 0:
            # It hauls the box to and fro.
            shift = (0, 1, 1, 0, -1, -1)[frame // 2 % 6]
        wide = max(map(len, picture))
        self.sprite(
            x + (width - wide) // 2 + shift, y + (height - len(picture)) // 2, picture
        )


__all__ = ["BOLD", "HEIGHT", "PLAIN", "REVERSE", "WIDTH", "WRONG", "Page", "wrap"]
