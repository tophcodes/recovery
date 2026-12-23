"""Shows the whole way with the test data: demo.py PROGRAM [--fast]

Copies the program's screen to its own output, so a recorder can run it.
"""

import os
import sys

from driver import SHARES, printed_lines
from screen import Screen

UP, DOWN, RIGHT, HOME, DELETE = "\x1b[A", "\x1b[B", "\x1b[C", "\x1b[H", "\x1b[3~"


def main() -> None:
    fast = "--fast" in sys.argv
    pause = (lambda seconds: 0.05) if fast else (lambda seconds: seconds)
    screen = Screen(
        sys.argv[1], "--directory", os.environ["DEMO_DIRECTORY"], copy=sys.stdout
    )

    def press(*keys: str, wait: float = 0.4) -> None:
        for key in keys:
            screen.child.send(key)
            screen.watch(pause(wait))

    screen.sees("Bevor es losgeht")
    screen.watch(pause(4))
    press("\r")
    screen.sees("Kein Gerät und kein Zugang")
    screen.watch(pause(3.5))
    press(DOWN)
    screen.sees("Es ist dunkel")
    screen.watch(pause(2.5))
    press("\r")
    # The small scenario, up to its checklist.
    screen.sees("P-01 Umsehen")
    screen.sees("halten sie.“")
    screen.watch(pause(1.5))
    press("\r")
    screen.sees("P-02 Sicherungen")
    press(" ", " ", " ", wait=0.8)
    screen.sees("▶ Das Licht ist wieder da")
    screen.watch(pause(1))
    press("\x1b")
    screen.sees("P-01 Umsehen")
    press("\x1b")
    screen.sees("Es ist dunkel")
    press(UP)
    screen.sees("Kein Gerät und kein Zugang")
    press("\r")
    # The recovery itself.
    screen.sees("Wir holen das!“")
    screen.watch(pause(1.5))
    press("\r")
    screen.sees("Testkarten zum Auswählen")
    screen.watch(pause(1.5))
    press(DOWN, " ", UP, " ", DOWN, DOWN, " ")
    screen.sees("Ausgewählt: 3")
    screen.watch(pause(1))
    press("\r")
    # A 6 where the card has a b, which the check characters find.
    screen.sees("Vollständig")
    screen.watch(pause(1.5))
    line = printed_lines(SHARES[1])[2]
    places = len(line[: line.index("b")].replace(" ", ""))
    press(*[UP] * 5, HOME, *[RIGHT] * places, wait=0.08)
    press(DELETE, "6")
    screen.sees("Zeile 2 passt nicht")
    screen.watch(pause(3))
    press("\x7f", "b")
    screen.sees("Vollständig")
    screen.watch(pause(1.2))
    press("\r")
    for position in (2, 3):
        screen.sees(f"Karte {position} von 3")
        screen.sees("Vollständig")
        screen.watch(pause(0.8))
        press("\r")
    screen.sees("6 Beenden und aufräumen")
    screen.watch(pause(4))
    for key, text in (("2", "Entfernen?"), ("j", "Erledigt."), ("4", "Repository: A")):
        press(key)
        screen.sees(text)
        screen.watch(pause(1.5))
    press("6")
    screen.sees("Trotzdem beenden?")
    screen.watch(pause(1))
    press("j")
    screen.sees("Alles davon löschen?")
    screen.watch(pause(1))
    press("j")
    screen.watch(1)


main()
