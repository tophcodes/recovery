"""Soot sprites in characters: black balls of fur in front of a light.

A seed decides the fur, the caller decides pose, expression and size. The light
is the text colour used as background, so a sprite is as dark as the terminal.
"""

import math
import random
from functools import lru_cache

# Characters at size 1. Each one holds 2 by 4 dots.
WIDTH, HEIGHT = 16, 7
BITS = ((0x01, 0x08), (0x02, 0x10), (0x04, 0x20), (0x40, 0x80))
# Quarters of a character: top left 1, top right 2, bottom left 4, right 8.
QUARTERS = " ▘▝▀▖▌▞▛▗▚▐▜▄▙▟█"
# Eyes of a small sprite, one character each, and how they look closed.
SMALL = {"joy": "^^", "wide": "◉◉", "wink": "^◉", "calm": "◡◡"}
SMALL |= {"curious": "◔◔", "startled": "○○"}
CLOSED = "━"

# What a character of the picture is made of.
FUR, EDGE, EYE = "fur", "edge", "eye"

# Elbow and hand of the left and right arm from the shoulder, for a radius of 49.
ARMS = {
    "rest": ((-14, 12, -13, 27), (14, 12, 13, 27)),
    "wave": ((-14, 12, -13, 27), (21, -9, 25, -41)),
    "cheer": ((-21, -9, -23, -43), (21, -9, 23, -43)),
    "point": ((-14, 12, -13, 27), (20, 1, 45, -7)),
    "carry": ((-24, -22, 4, -50), (24, -22, -4, -50)),
    "shrug": ((-17, 11, -33, -5), (17, 11, 33, -5)),
    "hide": ((-22, -40, 31, -47), (22, -40, -31, -47)),
    "search": ((-14, 12, -13, 27), (22, -22, -14, -37)),
}
# Frames after which everything repeats, four of them per second.
CYCLE = 24
SWAY = (0, 1, 1, 0, -1, -1)


def _line(dots: set, start: tuple, end: tuple, thick: int = 1) -> None:
    steps = int(max(abs(end[0] - start[0]), abs(end[1] - start[1])) * 2) + 1
    for at in range(steps + 1):
        x, y = (a + (b - a) * at / steps for a, b in zip(start, end, strict=True))
        for dx in range(thick):
            for dy in range(thick):
                dots.add((round(x) + dx, round(y) + dy))


def _curve(dots: set, a: tuple, b: tuple, c: tuple, thick: int) -> None:
    last = a
    for at in range(1, 9):
        t = at / 8
        here = tuple(
            (1 - t) ** 2 * p + 2 * t * (1 - t) * q + t * t * r
            for p, q, r in zip(a, b, c, strict=True)
        )
        _line(dots, last, here, thick)
        last = here


@lru_cache(maxsize=512)
def soot(seed: str, pose: str, expression: str, width: int, height: int, frame: int):
    """Lines of (character, what it is), or None where the light shines."""
    fur = random.Random(seed)
    scale = min(width / WIDTH, height / HEIGHT)
    columns, lines = round(WIDTH * scale), round(HEIGHT * scale)
    radius = 7.6 * scale
    unit = radius / 49
    thick = 1 if scale < 1.8 else 2
    sway = SWAY[frame % len(SWAY)]
    blink = frame % CYCLE == CYCLE - 1
    beat = frame // 2 % 2
    cx = columns - 0.5
    # A box over the head needs room above, arms do too.
    cy = lines * 2 + (3.4 if pose == "carry" else 1.2) * scale
    if pose == "cheer":
        cy -= beat * scale
    # Loose hair, limbs, and what is bright in front of the body.
    dark, solid, light = set(), set(), set()

    def around(angle: float, distance: float) -> tuple:
        # Hair bends to one side and back, more so at its tips.
        angle += sway * 0.05 * (distance / radius) ** 3
        return cx + distance * math.cos(angle), cy + distance * math.sin(angle) * 0.96

    count = int(44 + 10 * scale)
    for number in range(count):
        angle = (number + fur.uniform(-0.4, 0.4)) / count * math.tau
        slant = angle + fur.uniform(-0.18, 0.18)
        length = radius * fur.uniform(1.06, 1.24)
        _line(dark, around(angle, radius * 0.95), around(slant, length), thick)
    for _ in range(11):
        angle = fur.uniform(0, math.tau)
        length = radius * fur.uniform(1.3, 1.5)
        bend = angle + fur.uniform(-0.2, 0.2)
        _line(dark, around(angle, radius * 0.95), around(bend, length))

    # The arms, and with some poses their movement.
    moves = {"wave": (0, beat * 7), "shrug": (beat * 8, -beat * 8)}
    left, right = moves.get(pose, (0, 0))
    for side, arm, move in zip((-1, 1), ARMS[pose], (left, right), strict=True):
        shoulder = cx + side * (radius - 5 * unit), cy + 9 * unit
        ex, ey, hx, hy = (value * unit for value in arm)
        elbow = shoulder[0] + ex, shoulder[1] + ey
        hand = shoulder[0] + hx + move * unit * side, shoulder[1] + hy
        in_front = pose == "hide" or (pose == "search" and side > 0)
        if in_front and scale >= 1.8:
            _curve(light, shoulder, elbow, hand, thick + 2)
        _curve(solid, shoulder, elbow, hand, 1)
        turn = math.atan2(hand[1] - elbow[1], hand[0] - elbow[0])
        for spread in (-0.75, 0, 0.75):
            tip = 7 * unit
            finger = (
                hand[0] + math.cos(turn + spread) * tip,
                hand[1] + math.sin(turn + spread) * tip,
            )
            _line(solid if scale >= 1.8 else dark, hand, finger)
        if in_front:
            light -= solid
    if pose == "carry":
        x0, x1 = cx - 44 * unit, cx + 44 * unit
        y0, y1 = max(0, cy - 92 * unit), cy - 56 * unit
        for y in (y0, y0 + (y1 - y0) / 3, y1):
            _line(solid, (x0, y), (x1, y))
        for x in (x0, x1):
            _line(solid, (x, y0), (x, y1))
        for x in (cx - 8 * unit, cx + 8 * unit):
            _line(solid, (x, y0), (x, y0 + (y1 - y0) / 3))

    big = scale >= 1.8
    gap, eyes_y, size = 19 * unit, cy - 7 * unit, 14 * unit
    if big:
        _big_eyes(
            light, solid, expression, blink, cx, gap, eyes_y, size, frame, pose, unit
        )

    def character(column: int, row: int):
        dots = [(column * 2 + x, row * 4 + y) for y in range(4) for x in range(2)]
        body = [math.hypot(x - cx, (y - cy) / 0.96) <= radius for x, y in dots]
        white = [dot in light for dot in dots]
        if all(body):
            if not any(white):
                return " ", FUR
            quarters = 0
            for number, pair in enumerate(((0, 2), (1, 3), (4, 6), (5, 7))):
                if all(white[at] for at in pair):
                    quarters |= 1 << number
            return QUARTERS[quarters], EYE
        black = [
            (inside or dot in dark or dot in solid) and not bright
            for dot, inside, bright in zip(dots, body, white, strict=True)
        ]
        # Limbs and thick fur in quarters, a loose hair in dots.
        quarters = 0
        for number, pair in enumerate(((0, 2), (1, 3), (4, 6), (5, 7))):
            if all(black[at] for at in pair) or any(
                dots[at] in solid and black[at] for at in pair
            ):
                quarters |= 1 << number
        if quarters == 15:
            return " ", FUR
        if quarters:
            return QUARTERS[quarters], EDGE
        code = sum(
            BITS[y - row * 4][x - column * 2]
            for (x, y), is_black in zip(dots, black, strict=True)
            if is_black
        )
        return (chr(0x2800 + code), EDGE) if code else None

    picture = [[character(x, y) for x in range(columns)] for y in range(lines)]
    if not big:
        row = int(eyes_y // 4)
        for side, eye in zip((-1, 1), SMALL[expression], strict=True):
            column = int((cx + side * max(gap, 3)) // 2)
            picture[row][column] = (CLOSED if blink else eye, EYE)
    return picture


def _big_eyes(
    light, solid, expression, blink, cx, gap, y, size, frame, pose, unit
) -> None:
    """Ovals with pupils, or arcs. Drawn into the dots."""
    wide = {"curious": 1.0, "startled": 1.35}.get(expression, 1.12)
    small = {"startled": 3 * unit}.get(expression, 5.4 * unit)
    look = (0, 0)
    if pose in ("search", "hide") or expression == "curious":
        look = ((-4, 1), (3, 1), (0, 4), (4, -3))[frame // 6 % 4]
    if pose == "point":
        look = (5, 0)
    for side in (-1, 1):
        x = cx + side * gap
        arc = (
            expression in ("joy", "calm")
            or blink
            or (expression == "wink" and side < 0)
        )
        reach = int(size * wide) + 2
        for dx in range(-reach, reach + 1):
            for dy in range(-reach, reach + 1):
                dot = round(x) + dx, round(y) + dy
                if arc:
                    # Half a ring, open below for joy, above for calm.
                    ring = math.hypot(dx / size, dy / (size * 1.1))
                    up = -1 if expression == "calm" else 1
                    if blink:
                        hit = abs(dy) <= max(1, size / 5) and abs(dx) <= size
                    else:
                        hit = 0.62 <= ring <= 1.05 and dy * up <= size * 0.15
                    if hit:
                        light.add(dot)
                        solid.discard(dot)
                elif math.hypot(dx / size, dy / (size * wide)) <= 1:
                    pupil = math.hypot(dx - look[0] * unit, dy - look[1] * unit)
                    if pupil > max(small, 1.5):
                        light.add(dot)
                        solid.discard(dot)


class Sprites:
    """The built-in sprites, or the pictures of the configuration."""

    def __init__(self, frames: dict | None):
        self.frames = frames

    def picture(
        self, look: dict, seed: str, width: int, height: int, frame: int
    ) -> list:
        """A picture that fits, as lines of characters."""
        if not self.frames:
            cycle = CYCLE if frame >= 0 else 1
            size = min(width / WIDTH, height / HEIGHT, 5)
            return soot(
                seed,
                look["pose"],
                look["expression"],
                round(WIDTH * size),
                round(HEIGHT * size),
                max(frame, 0) % cycle,
            )
        frames = self.frames["carry" if look["pose"] == "carry" else "wave"]
        return [
            [(character, EDGE) for character in line]
            for line in frames[max(frame, 0) % len(frames)]
        ]
