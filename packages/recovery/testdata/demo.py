"""Shows the whole way with the test data: demo.py PROGRAM [--fast]

Copies the program's screen to its own output, so a recorder can run it.
"""

import os
import sys

from driver import SHARES, printed_lines
from screen import Screen

UP, DOWN, RIGHT, DELETE = "\x1b[A", "\x1b[B", "\x1b[C", "\x1b[3~"


def main() -> None:
    fast = "--fast" in sys.argv
    pause = (lambda seconds: 0.02) if fast else (lambda seconds: seconds)
    screen = Screen(
        sys.argv[1], "--directory", os.environ["DEMO_DIRECTORY"], copy=sys.stdout
    )
    screen.sees("Leg die Karten bereit.")
    screen.watch(pause(4))
    screen.types("\r")
    # The first card gets typed, with a 6 where the card has a b.
    screen.sees("Karte 1 von 3")
    screen.watch(pause(2))
    lines = printed_lines(SHARES[1])
    at = lines[2].index("b")
    screen.types("".join(lines[:2]), pause(0.03))
    screen.types(lines[2][:at] + "6" + lines[2][at + 1 :], pause(0.05))
    screen.sees("Zeile 2 passt nicht")
    screen.watch(pause(4))
    places = len(lines[2][:at].replace(" ", ""))
    for key in (UP, *[RIGHT] * places, DELETE):
        screen.child.send(key)
        screen.watch(pause(0.3))
    screen.child.send("b")
    screen.sees("weiter in Zeile 3")
    screen.watch(pause(2))
    screen.child.send(DOWN)
    screen.watch(pause(0.4))
    screen.types("".join(lines[3:]), pause(0.03))
    screen.sees("Vollständig")
    screen.watch(pause(2))
    screen.types("\r")
    for position, share in ((2, SHARES[0]), (3, SHARES[2])):
        screen.sees(f"Karte {position} von 3")
        screen.watch(pause(1))
        screen.pastes("\n".join(printed_lines(share)))
        screen.sees("Vollständig")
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
