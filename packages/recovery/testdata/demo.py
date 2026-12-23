"""Shows the whole way with the test data: demo.py PROGRAM [--fast]

Copies the program's screen to its own output, so a recorder can run it.
"""

import os
import sys

from driver import SHARES, printed_lines
from screen import Screen

UP, DOWN, HOME, END = "\x1b[A", "\x1b[B", "\x1b[H", "\x1b[F"


def main() -> None:
    fast = "--fast" in sys.argv
    pause = (lambda seconds: 0.02) if fast else (lambda seconds: seconds)
    screen = Screen(
        sys.argv[1], "--directory", os.environ["DEMO_DIRECTORY"], copy=sys.stdout
    )
    screen.sees("Leg die Karten bereit.")
    screen.watch(pause(4))
    screen.types("\r")
    # The first card gets typed, and one mistake in it corrected.
    screen.sees("Karte 1 von 3")
    screen.watch(pause(2))
    lines = printed_lines(SHARES[0])
    screen.types("".join(lines[:3]), pause(0.03))
    screen.types("o" + lines[3][1:] + lines[4][:9], pause(0.03))
    screen.sees("Zeile 3, Zeichen 1")
    screen.watch(pause(2.5))
    for key in (UP, HOME, "\x1b[3~", lines[3][0]):
        screen.child.send(key)
        screen.watch(pause(0.6))
    for key in (DOWN, END):
        screen.child.send(key)
        screen.watch(pause(0.4))
    screen.types(lines[4][9:] + "".join(lines[5:]), pause(0.03))
    screen.sees("Vollständig.")
    screen.watch(pause(2))
    screen.types("\r")
    for position, share in enumerate(SHARES[1:3], 2):
        screen.sees(f"Karte {position} von 3")
        screen.watch(pause(1))
        screen.pastes(share)
        screen.sees("Vollständig.")
        screen.watch(pause(1.2))
        screen.types("\r")
    screen.sees("6 Beenden und aufräumen")
    screen.watch(pause(4))
    for key, text in (("2", "Entfernen?"), ("j", "Erledigt."), ("4", "Repository: A")):
        screen.types(key)
        screen.sees(text)
        screen.watch(pause(2))
    screen.types("5")
    screen.sees("Gesichert in")
    screen.watch(pause(3))
    screen.types("6")
    screen.sees("Alles davon löschen?")
    screen.watch(pause(2))
    screen.types("j")
    screen.watch(1)


main()
