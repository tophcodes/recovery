"""The styled display on 80 by 24, and when the plain one takes its place."""

import os
import re
from pathlib import Path

import pytest
from driver import SHARES
from screen import Screen
from test_recovery import no_share_in, work

SPRITE = re.compile("[\u2801-\u28ff]")


def start(**options) -> Screen:
    return Screen(os.environ["current"], "--directory", str(work()), **options)


def framed(screen: Screen) -> None:
    lines = screen.page.display
    assert lines[0].startswith("  RECOVERY SYSTEM ")
    assert lines[0].rstrip().endswith("UTC+00:00")
    assert lines[1] == lines[22] == "━" * 80
    assert "Strg+C" in lines[23]
    # Every page of the program fits, down to the empty line above the frame.
    assert not lines[21].strip()


def test_styled_pages():
    screen = start()
    screen.sees("Leg die Karten bereit.")
    screen.sees("Wir holen das!")
    assert SPRITE.search("".join(screen.page.display))
    framed(screen)
    screen.types("\r")
    for position, share in enumerate(SHARES[:3], 1):
        screen.types_share(position, share)
        no_share_in("".join(screen.page.display))
        # No sprite and no joke beside the shares.
        assert not SPRITE.search("".join(screen.page.display))
    screen.sees("DER TRESOR IST OFFEN: https://localhost:")
    screen.sees("6 Beenden und aufräumen")
    framed(screen)
    screen.types("4")
    screen.sees("Repository: Anzahl 1")
    screen.sees("6 Beenden und aufräumen")
    framed(screen)
    screen.types("6")
    screen.sees("Trotzdem beenden?")
    screen.types("j")
    screen.sees("Alles davon löschen?")
    screen.types("j")
    screen.watch(2)
    assert screen.raw.rstrip().endswith("Gelöscht.")
    assert not Path(work()).exists()
    no_share_in(screen.raw)


@pytest.mark.parametrize(
    "options", [{"NO_COLOR": "1"}, {"TERM": "dumb"}, {"LC_ALL": "C"}]
)
def test_styled_steps_aside(options):
    screen = start(**options)
    screen.watch(1.5)
    assert "Weiter mit Enter" in screen.raw
    assert "\x1b" not in screen.raw
