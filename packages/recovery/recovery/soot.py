"""Soot sprites in text: a ball of fur with thin hairs drawn from braille dots,
two round eyes and thin arms. A seed decides the hairs."""

import math
import random

# Characters. Each one holds 2 by 4 dots.
WIDTH, HEIGHT = 16, 7
BITS = ((0x01, 0x08), (0x02, 0x10), (0x04, 0x20), (0x40, 0x80))
# The body, by which quarters of a character it fills: top left 1, top right 2,
# bottom left 4, bottom right 8.
QUARTERS = " ▘▝▀▖▌▞▛▗▚▐▜▄▙▟█"
# Open and closed. The page draws them dark on the light body.
EYES = "◉━"


def _line(dots: set, start: tuple, end: tuple) -> None:
    steps = int(max(abs(end[0] - start[0]), abs(end[1] - start[1])) * 2) + 1
    for at in range(steps + 1):
        x, y = (a + (b - a) * at / steps for a, b in zip(start, end, strict=True))
        dots.add((round(x), round(y)))


def soot(pose: str, frame: int, seed: int = 5) -> list[str]:
    fur = random.Random(seed)
    cx, cy, radius = 15.5, 14.5, 8
    hairs = set()
    # Hairs leave the ball at a slant, each a little different.
    for number in range(26):
        angle = (number + fur.uniform(-0.35, 0.35)) / 26 * math.tau
        slant = angle + fur.uniform(-0.25, 0.25)
        length = radius + fur.choice((2.6, 3.6, 5))
        start = cx + radius * math.cos(angle), cy + radius * math.sin(angle)
        end = cx + length * math.cos(slant), cy + length * math.sin(slant)
        _line(hairs, start, end)
    left, right = (cx - radius, cy + 1), (cx + radius, cy + 1)
    if pose == "carry":
        for side, elbow, hand in ((left, 3, 6), (right, 28, 25)):
            _line(hairs, side, (elbow, cy - 5))
            _line(hairs, (elbow, cy - 5), (hand, 5))
        for y in (0, 5):
            _line(hairs, (6, y), (25, y))
        for x in (6, 15, 25):
            _line(hairs, (x, 0), (x, 5))
    else:
        _line(hairs, left, (left[0] - 5, cy + 5))
        _line(hairs, right, (right[0] + 5, cy - 2))
        up = -9 if frame % 2 else -6
        _line(hairs, (right[0] + 5, cy - 2), (right[0] + 6, cy + up))

    def character(column: int, row: int) -> str:
        quarters = sum(
            1 << (y * 2 + x)
            for y in (0, 1)
            for x in (0, 1)
            if math.hypot(column * 2 + x - cx, row * 4 + y * 2 + 0.5 - cy) <= radius
        )
        if quarters:
            return QUARTERS[quarters]
        code = sum(
            bit
            for y, line in enumerate(BITS)
            for x, bit in enumerate(line)
            if (column * 2 + x, row * 4 + y) in hairs
        )
        return chr(0x2800 + code) if code else " "

    rows = [
        "".join(character(column, row) for column in range(WIDTH))
        for row in range(HEIGHT)
    ]
    eye = EYES[frame % 12 == 11]
    rows[3] = f"{rows[3][:6]}{eye}{rows[3][7:9]}{eye}{rows[3][10:]}"
    return rows


class Sprites:
    """The built-in sprite, or the pictures of the configuration."""

    def __init__(self, frames: dict | None):
        self.frames = frames or {
            pose: [soot(pose, frame) for frame in range(12)]
            for pose in ("wave", "carry")
        }
        lines = [line for f in self.frames.values() for p in f for line in p]
        self.width = max(map(len, lines))

    def picture(self, pose: str, frame: int) -> list[str]:
        frames = self.frames[pose]
        return [line.ljust(self.width) for line in frames[frame % len(frames)]]
