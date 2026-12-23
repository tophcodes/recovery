"""Shows the whole way with the test data: demo.py PROGRAM [--fast]

Copies the program's screen to its own output, so a recorder can run it.
"""

import os
import sys

from driver import SHARES
from screen import Screen


def main() -> None:
    fast = "--fast" in sys.argv
    pause = (lambda seconds: 0.05) if fast else (lambda seconds: seconds)
    screen = Screen(
        sys.argv[1], "--directory", os.environ["DEMO_DIRECTORY"], copy=sys.stdout
    )
    screen.sees("Leg die Karten bereit.")
    screen.watch(pause(4))
    screen.types("\r")
    for position, share in enumerate(SHARES[:3], 1):
        screen.types_share(position, share, 0 if fast or position > 1 else 0.03)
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
