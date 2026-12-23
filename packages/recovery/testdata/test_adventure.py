"""The adventure around the recovery: start screen, scenarios, rooms, sizes of
the window, and the demo with its cards to choose from."""

import json
import os
import re
import time
from pathlib import Path

from driver import SHARES, Reader, login, printed_lines
from screen import Screen
from test_recovery import enter, no_share_in, start, work
from test_styled import DOWN, RIGHT, UP, first_card, nothing_left, shown
from test_styled import start as styled


def demo(**options) -> Screen:
    return Screen(os.environ["demo"], "--directory", str(work()), **options)


def test_start_and_leave():
    screen = styled()
    screen.sees("Bevor es losgeht")
    screen.sees("Ist jemand in Gefahr, ruf zuerst 112 an.")
    display = screen.page.display
    assert display[0].startswith(" RECOVERY SYSTEM ")
    assert re.search(r"\d\d:\d\d:\d\d $", display[0])
    assert display[1].endswith(" UTC+00:00 ")
    assert "Enter" in display[23]
    # No asks once more, and the first answer there is to stay.
    screen.types("n")
    screen.sees("Beenden?")
    screen.types("\r")
    screen.sees("Bevor es losgeht")
    screen.child.send(RIGHT)
    screen.types("\r")
    screen.sees("Beenden?")
    screen.child.send(RIGHT)
    screen.types("\r")
    screen.watch(2)
    assert screen.raw.rstrip().endswith("Bis dann. Es wurde nichts verändert.")
    assert not work().exists()
    nothing_left(screen)


def test_walk_through_rooms():
    screen = styled()
    screen.begins("Strom weg")
    screen.sees("P-01 Umsehen")
    screen.sees("1/3 Umsehen")
    screen.sees("- eine Taschenlampe")
    screen.types("\r")
    # A checklist, whose ticks are still there after a step back.
    screen.sees("Noch offen: 3")
    screen.sees("▣ Sicherungen")
    screen.types(" ")
    screen.sees("Noch offen: 2")
    screen.types("\x1b")
    screen.sees("P-01 Umsehen")
    screen.types("\r")
    screen.sees("Noch offen: 2")
    screen.sees("[x] Zieh den Stecker")
    screen.types("  ")
    screen.sees("▶ Das Licht ist wieder da → P-04")
    screen.types("?")
    screen.sees("Pfeile wählen, Enter bestätigt")
    screen.types("\r")
    # Another way out, beside the line of the progress.
    screen.sees("▶ Das Licht ist wieder da → P-04")
    screen.child.send(DOWN)
    screen.sees("▶ Es bleibt dunkel → P-03")
    screen.types("\r")
    screen.sees("P-03 Warten")
    screen.types("\r")
    screen.sees("Hier endet der Weg.")
    screen.sees("3/3 Licht an")
    screen.types("q")
    screen.sees("Beenden?")
    screen.types("\x1b")
    screen.sees("Hier endet der Weg.")
    screen.types("\r")
    screen.sees("Es ist dunkel, und nichts läuft mehr.")
    # From here Escape leads to the start.
    screen.types("\x1b")
    screen.sees("Bevor es losgeht")


def test_speech_is_typed_and_skipped():
    screen = styled()
    screen.begins("Strom weg", motion=True)
    screen.sees("„Kuckuck!")
    assert "halten sie.“" not in screen.text
    screen.types("\r")
    screen.sees("halten sie.“", seconds=0.5)
    screen.sees("P-01 Umsehen")
    screen.types("\r")
    screen.sees("P-02 Sicherungen")


def test_motion_stops():
    screen = styled()
    screen.sees("Bevor es losgeht")
    before = len(screen.raw)
    screen.watch(2)
    moving = len(screen.raw) - before
    screen.types("m")
    screen.watch(0.5)
    before = len(screen.raw)
    screen.watch(2)
    # At most the clock, which has no seconds now.
    assert len(screen.raw) - before < 300 < moving


def test_resize():
    screen = first_card()
    screen.types("1" + "".join(printed_lines(SHARES[0])[1:3]))
    screen.sees("weiter in Zeile 3")
    for size in ((150, 45), (100, 30), (80, 24)):
        screen.resize(*size)
        screen.sees("weiter in Zeile 3")
        screen.watch(0.3)
        display = screen.page.display
        assert display[0].rstrip().endswith(time.strftime(":%M", time.gmtime()))
        assert "Esc" in display[-1]
        assert len(display[-1]) == size[0]
        assert "▣ Share-Karten" in screen.text
    assert shown(screen, SHARES[0])[:3] == [True] * 3


def test_small_window():
    screen = styled(size=(75, 40))
    screen.sees("Das Fenster ist zu klein: 75 x 40. Gebraucht werden 80 x 24.")
    # Keys for the page behind it do nothing.
    screen.types("\r\r")
    screen.resize(80, 24)
    screen.sees("Bevor es losgeht")
    screen.begins()
    screen.types("\r")
    screen.sees("Karte 1 von 3")
    lines = printed_lines(SHARES[0])
    screen.types("1" + "".join(lines[1:3]))
    screen.sees("weiter in Zeile 3")
    screen.resize(80, 20)
    screen.sees("Das Fenster ist zu klein: 80 x 20.")
    no_share_in("".join(screen.page.display))
    assert screen.page.cursor.hidden
    # The plain display goes on with what is typed.
    screen.types("p")
    screen.sees("Zeile 3 von 7:")
    assert lines[2] in "".join(screen.page.display)
    for line in lines[3:]:
        screen.types(line + "\r")
    screen.sees("Stimmt alles?")


def test_plain_covers_the_scenarios():
    reader = start()
    reader.sees("[j/n]")
    reader.types("j")
    reader.sees("2 Strom weg")
    reader.sees("beenden:")
    reader.types("2")
    reader.sees("P-01 Umsehen")
    reader.sees("1 Nur bei mir ist es dunkel > P-02")
    reader.sees("beenden:")
    reader.types("?")
    reader.sees("ohne etwas kaputt zu machen")
    reader.sees("beenden:")
    reader.types("1")
    for answer in "jnj":
        reader.sees("Erledigt? [j/n]")
        reader.types(answer)
    reader.sees("Noch offen: 1")
    reader.sees("beenden:")
    reader.types("z")
    reader.sees("P-01 Umsehen")
    reader.sees("beenden:")
    reader.types("2")
    reader.sees("P-03 Warten")
    reader.sees("beenden:")
    reader.types("1")
    reader.sees("Hier endet der Weg.")
    reader.sees("beenden:")
    reader.types("q")
    reader.sees("Bis dann.")
    assert reader.ends() == 0


def test_demo_cards():
    """Three cards from the list, and the vault opens with the login shown."""
    screen = demo()
    # The start screen is the first thing that the program shows.
    screen.sees("Bevor es losgeht")
    assert screen.raw.startswith("\x1b[?1049h")
    screen.begins()
    screen.types("\r")
    screen.sees("Testkarten zum Auswählen")
    assert " DEMO " in screen.page.display[0]
    screen.types(" ")
    screen.child.send(DOWN + DOWN)
    screen.types(" ")
    screen.sees("Ausgewählt: 2")
    # Taken away again, and others instead.
    screen.types(" ")
    screen.sees("Ausgewählt: 1")
    screen.child.send(DOWN)
    screen.types(" ")
    screen.child.send(UP + UP)
    screen.types(" ")
    screen.sees("Ausgewählt: 3")
    screen.types("\r")
    for position, number in enumerate((1, 4, 2), 1):
        screen.sees(f"Karte {position} von 3")
        screen.sees("Vollständig")
        assert shown(screen, SHARES[number - 1]) == [True] * 8
        screen.types("\r")
    screen.sees("DER TRESOR IST OFFEN: https://localhost:")
    screen.sees("Anmelden mit test@example.com und nur-ein-test.")
    screen.sees("6 Beenden und aufräumen")
    address = re.search(r"https://localhost:\d+", screen.text)[0]
    assert login(address) == "second factor"


def test_demo_by_hand():
    screen = demo()
    screen.begins()
    screen.types("\r")
    screen.sees("Testkarten zum Auswählen")
    screen.types("\r")
    for position, share in enumerate(SHARES[:3], 1):
        screen.sees(f"Karte {position} von 3")
        no_share_in("".join(screen.page.display))
        screen.types_share(position, share)
    screen.sees("DER TRESOR IST OFFEN")


def test_demo_in_plain_mode():
    reader = Reader(os.environ["demo"], "--plain", "--directory", str(work()))
    enter(reader)
    reader.sees("Ohne Nummer tippst du selbst:")
    reader.types("2 5 6")
    for _ in range(3):
        reader.sees("Stimmt alles?")
        reader.types("")
    reader.address()
    reader.sees("nur-ein-test")


def test_no_demo_in_a_real_program():
    """Neither its code nor its cards, whatever the environment says."""
    script = Path(os.environ["current"]).read_text()
    config = Path(re.search(r"--config (\S+)", script)[1]).read_text()
    no_share_in(config)
    assert not {"cards", "demo"} & json.loads(config).keys()
    code = Path(re.search(r"PYTHONPATH='?([^\s':]+)'?\n", script)[1])
    sources = "".join(path.read_text() for path in code.rglob("*.py"))
    assert "class Flow" in sources
    assert not re.search("recovery_demo|pick_cards|RECOVERY_DEMO|DEMO", sources)
    demo_script = Path(os.environ["demo"]).read_text()
    cards = re.search(r"RECOVERY_DEMO='?([^\s']+)", demo_script)[1]
    assert SHARES[0] in Path(cards).read_text()
    screen = styled(RECOVERY_DEMO=cards)
    screen.begins()
    screen.types("\r")
    screen.sees("Karte 1 von 3")
    assert "DEMO" not in screen.raw
    no_share_in(screen.raw)
