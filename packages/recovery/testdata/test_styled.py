"""The styled display on 80 by 24, and when the plain one takes its place."""

import json
import os
import re
import signal
import subprocess
import time
from pathlib import Path

import pytest
from driver import SHARES, check_of, printed_lines, raw_lines
from screen import Screen
from test_recovery import in_files, no_share_in, work

SPRITE = re.compile("[\u2801-\u28ff\u2596-\u259d\u259f]")
UP, DOWN, RIGHT, LEFT = ("\x1b[" + key for key in "ABCD")
HOME, END, DELETE = "\x1b[H", "\x1b[F", "\x1b[3~"


def start(which: str = "current", *arguments: str, **options) -> Screen:
    program = os.environ[which]
    return Screen(program, "--directory", str(work()), *arguments, **options)


def first_card(which: str = "current", *arguments: str) -> Screen:
    screen = start(which, *arguments)
    screen.begins()
    screen.types("\r")
    screen.sees("Karte 1 von 3")
    return screen


def framed(screen: Screen) -> None:
    lines = screen.page.display
    assert lines[0].startswith(" RECOVERY SYSTEM ")
    assert re.search(r"\d\d:\d\d $", lines[0])
    assert lines[1].endswith(" UTC+00:00 ")
    assert lines[2].startswith("┏━")
    assert lines[22].startswith("┗━")
    assert " Esc  zurück" in lines[23]
    # Every page of the program fits, down to an empty line above the border.
    assert not lines[21][1:57].strip()


def typed(share: str) -> str:
    """The lines of the card without what sets the characters apart."""
    return re.sub("[ =]", "", "".join(printed_lines(share)[1:]))


def shown(screen: Screen, share: str) -> list[bool]:
    """Which lines of the card the box shows."""
    box = "\n".join(screen.box)
    return [line in box for line in printed_lines(share)]


def nothing_left(screen: Screen) -> None:
    """All of it was on the second screen, which was wiped and never scrolled."""
    before, rest = screen.raw.split("\x1b[?1049h")
    inside, after = rest.split("\x1b[?1049l")
    no_share_in(before + after)
    assert "\n" not in inside
    assert inside.endswith("\x1b[2J\x1b[H\x1b[?25h")
    assert "\x1b[?2004l" in inside
    assert not in_files(SHARES)


def test_styled_pages():
    screen = start()
    screen.begins()
    screen.sees("Wir holen das!")
    assert SPRITE.search("".join(screen.page.display))
    screen.types("\r")
    for position, share in enumerate(SHARES[:3], 1):
        screen.sees(f"Karte {position} von 3")
        framed(screen)
        # What was confirmed is gone, except for the number of the card.
        no_share_in("".join(screen.page.display))
        if position == 3:
            screen.sees("Schon da: Karte Nummer 1, 2")
        # No sprite and no joke beside the shares.
        assert not SPRITE.search("".join(screen.page.display))
        screen.types_share(position, share)
    screen.sees("DER TRESOR IST OFFEN: https://localhost:")
    screen.sees("6 Beenden und aufräumen")
    framed(screen)
    no_share_in("".join(screen.page.display))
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
    assert "AGE-SECRET" not in screen.raw
    nothing_left(screen)


def test_box_looks_like_the_card():
    screen = first_card()
    screen.sees("Schaut niemand zu, wird kein Bildschirm geteilt?")
    screen.sees("Tippe jede Zeile samt den zwei Prüfzeichen am Ende ab.")
    # Typed without any space, in capitals.
    screen.types("1" + typed(SHARES[0]).upper())
    screen.sees("Vollständig")
    assert shown(screen, SHARES[0]) == [True] * 8
    assert [line.split()[-1] for line in screen.box[1:]] == ["26/26"] * 6 + ["6/6"]
    framed(screen)
    assert {len(line) for line in screen.box} == {screen.edge}
    screen.types("\t")
    screen.sees("•••• ••••")
    assert shown(screen, SHARES[0])[1:] == [False] * 7
    no_share_in("".join(screen.page.display))
    screen.types("\t")
    screen.sees(printed_lines(SHARES[0])[1])
    # Ctrl+U empties it.
    screen.types("\x15")
    screen.sees("0/26")
    no_share_in("".join(screen.page.display))


def test_box_edited_in_the_middle():
    screen = first_card()
    text = typed(SHARES[0])
    screen.types("1" + text[:54] + "g" + text[54:90])
    screen.sees("Zeile 3, Zeichen 3 gibt es auf keiner Karte.")
    screen.sees("13/26")
    assert screen.reversed.startswith("g")
    # The line of the cursor has one mark, the wrong line has another.
    assert screen.box[3].endswith("26/26!")
    assert screen.box[4].startswith(" ▶ 4")
    assert "!" not in screen.box[4]
    for key in (UP, HOME, RIGHT, RIGHT):
        screen.child.send(key)
    screen.watch(0.5)
    line, character = screen.under_cursor
    assert "▶ 3" in line
    assert character == "g"
    # A cursor on it inverts it back, the other marks stay.
    assert line.count("!") == 1
    cursor = screen.page.cursor
    assert screen.page.buffer[cursor.y][cursor.x].underscore
    screen.child.send(DELETE)
    screen.sees(f"Noch {len(text) - 90} Zeichen, weiter in Zeile 4 von 7.")
    assert screen.reversed == ""
    # Left and backspace take out a right one, which is then typed again.
    screen.child.send(LEFT + "\x7f" + text[52])
    for key in (DOWN, DOWN, END):
        screen.child.send(key)
    screen.types(text[90:])
    screen.sees("Vollständig")
    assert shown(screen, SHARES[0]) == [True] * 8
    # Enter does nothing before the card is complete.
    screen.child.send("\x7f\r")
    screen.sees("Noch 1 Zeichen, weiter in Zeile 7 von 7.")
    screen.sees("Karte 1 von 3")


def test_box_finds_a_wrong_digit():
    """Every character is one that cards have, only the check finds it."""
    screen = first_card()
    text = typed(SHARES[1])
    at = 26 + text[26:].index("b")
    wrong = text[:at] + "6" + text[at + 1 :]
    screen.types("2" + wrong[:51])
    screen.sees("Noch 111 Zeichen, weiter in Zeile 2 von 7.")
    # At once, with the last character of the line.
    screen.types(wrong[51])
    screen.sees("Zeile 2 passt nicht zu ihren Prüfzeichen, den letzten zwei.")
    assert screen.reversed == text[50:52]
    assert screen.box[2].endswith("26/26!")
    screen.types(wrong[52:])
    screen.sees("6/6")
    framed(screen)
    # Such a card cannot be confirmed.
    screen.types("\r")
    screen.watch(0.5)
    screen.sees("Karte 1 von 3")
    screen.sees("Zeile 2 passt nicht")
    for key in [UP] * 5 + [HOME] + [RIGHT] * (at - 26) + [DELETE, "b"]:
        screen.child.send(key)
    screen.sees("Vollständig, alle Prüfzeichen passen.")
    assert screen.reversed == ""
    screen.types("\r")
    screen.sees("Karte 2 von 3")


def test_box_without_check_characters():
    """For cards that were made without them."""
    screen = first_card("unchecked")
    screen.sees("Tippe die Karte ab.")
    assert "Prüfzeichen" not in screen.text
    screen.types("".join(raw_lines(SHARES[0])))
    screen.sees("Vollständig. Vergleiche noch einmal jede Zeile")
    assert [line.split()[-1] for line in screen.box[1:]] == ["24/24"] * 6 + ["4/4"]
    box = "\n".join(screen.box)
    assert "=" not in box
    assert all(line in box for line in raw_lines(SHARES[0]))
    screen.types("\r")
    screen.sees("Karte 2 von 3")


def test_box_pasted_and_reopened():
    screen = first_card()
    screen.pastes("\n".join(printed_lines(SHARES[0])).upper())
    screen.sees("Vollständig")
    screen.types("\r")
    screen.sees("Karte 2 von 3")
    screen.pastes(SHARES[0])
    screen.sees("Karte Nummer 1 hast du schon eingegeben.")
    # The line of ssss itself, in which nothing finds a wrong digit.
    lines = raw_lines(SHARES[1])
    wrong = ("0" if lines[4][0] != "0" else "1") + lines[4][1:]
    screen.pastes(" ".join([lines[0] + lines[1], *lines[2:4], wrong, *lines[5:]]))
    screen.sees("Vollständig")
    screen.types("\r")
    screen.sees("Karte 3 von 3")
    screen.pastes(SHARES[2])
    screen.sees("Vollständig")
    screen.types("\r")
    screen.sees("ergeben keinen Schlüssel")
    screen.sees("Welche Karte ansehen? 1, 2, 3 oder Enter für alle:")
    no_share_in("".join(screen.page.display))
    screen.types("2\r")
    screen.sees("Karte 2 von 3")
    screen.sees(wrong)
    for key in [UP] * 3 + [HOME, DELETE, lines[4][0]]:
        screen.child.send(key)
    screen.sees(lines[4])
    screen.types("\r")
    screen.sees("DER TRESOR IST OFFEN: https://localhost:")
    no_share_in("".join(screen.page.display))


def test_box_scrolls():
    """154 digits in 39 short lines, and eleven cards of a post-quantum key."""
    screen = start("narrow")
    screen.card, screen.full = "Card {} of 11", "Complete"
    screen.begins("Everything is gone")
    screen.types("\r")
    screen.sees("Card 1 of 11")
    digits = "0123456789abcdef" * 9 + "0123456789"
    lines = [digits[at : at + 4] for at in range(0, 154, 4)]
    checked = (line + check_of(1, at, line) for at, line in enumerate(lines, 1))
    screen.types("01" + "".join(checked))
    screen.sees("Complete")
    assert not screen.page.display[21][1:57].strip()
    assert screen.box[-1].startswith(" ▶39 89")
    assert "4/4" in screen.box[-1]
    assert len({len(line) for line in screen.box}) == 1
    for _ in range(45):
        screen.child.send(UP)
    screen.sees("1 0123")
    assert screen.box[0].startswith(" ▶ ")
    assert "…" in "".join(line for line in screen.page.display if "╰" in line)
    for _ in range(12):
        screen.child.send(DOWN)
    screen.watch(0.5)
    assert "▶12" in screen.under_cursor[0]


def test_box_with_a_long_key():
    """The same lines as printed, with the last one half as long."""
    screen = start("post_quantum")
    screen.card, screen.full = "Card {} of 11", "Complete"
    screen.begins("Everything is gone")
    screen.types("\r")
    for position in range(1, 11):
        share = f"spare-{position:02}-{'0123456789ab' * 12}{position:010}"
        screen.types_share(position, share)
    screen.sees("Card 11 of 11")
    screen.sees("Already here: card number 1, 2, 3, 4, 5, 6, 7, 8, 9, 10")
    share = f"spare-11-{'0123456789ab' * 12}0123456789"
    screen.types("".join(printed_lines(share)))
    screen.sees("Complete")
    assert len(screen.box) == 8
    assert "12/12" in screen.box[-1]
    assert not screen.page.display[21][1:57].strip()


@pytest.mark.parametrize("how", [signal.SIGINT, signal.SIGTERM, signal.SIGHUP])
def test_nothing_left_after_a_signal(how):
    screen = first_card()
    screen.types("1" + typed(SHARES[0])[:-4])
    screen.sees("Noch 4 Zeichen")
    if how == signal.SIGINT:
        screen.child.send("\x03")
    else:
        # The wrapper of the program has replaced itself with it.
        screen.child.kill(how)
    screen.watch(3)
    screen.child.expect(r".*$")
    assert "Bis dann. Es wurde nichts verändert." in " ".join(screen.raw.split())
    nothing_left(screen)


def test_nothing_left_after_a_crash():
    """A text is missing, so the program fails while it knows a share."""
    script = Path(os.environ["current"]).read_text()
    config = json.loads(Path(re.search(r"--config (\S+)", script)[1]).read_text())
    del config["texts"]["share_complete"]
    broken = Path(os.environ["TMPDIR"], "config.json")
    broken.write_text(json.dumps(config))
    screen = first_card("current", "--config", str(broken))
    screen.pastes(SHARES[0])
    screen.sees("Vollständig")
    screen.types("\r")
    screen.watch(3)
    assert "KeyError" in screen.raw
    nothing_left(screen)


def test_scrollback_of_a_real_terminal():
    """tmux keeps a history, as the usual terminals do."""

    def tmux(*command: str, text: str | None = None) -> str:
        done = subprocess.run(
            ["tmux", "-S", os.environ["TMPDIR"] + "/tmux", "-f", "/dev/null", *command],
            input=text,
            capture_output=True,
            text=True,
            check=True,
        )
        return done.stdout

    def sees(text: str) -> None:
        end = time.monotonic() + 20
        while text not in (page := tmux("capture-pane", "-p")):
            assert time.monotonic() < end, page
            time.sleep(0.05)

    os.environ["LC_ALL"] = "C.UTF-8"
    tmux("new-session", "-d", "-x", "80", "-y", "24", "sh")
    program = f"{os.environ['current']} --directory {work()}"
    tmux("send-keys", f"seq 100; {program}; echo gone", "Enter")
    for page, key in (
        ("Möchtest du anfangen?", "m"),
        ("Möchtest du anfangen?", "Enter"),
        ("Kein Gerät", "Enter"),
        ("Leg die Karten bereit.", "Enter"),
    ):
        sees(page)
        tmux("send-keys", key)
    sees("Karte 1 von 3")
    tmux("load-buffer", "-", text="\n".join(printed_lines(SHARES[0])))
    tmux("paste-buffer", "-p")
    sees("Vollständig")
    sees(printed_lines(SHARES[0])[2])
    tmux("send-keys", "C-c")
    sees("gone")
    # Everything: the page, the history, and the second screen if it is there.
    everything = tmux("capture-pane", "-p", "-S", "-", "-E", "-")
    everything += tmux("capture-pane", "-p", "-a", "-q")
    assert "\n42\n" in everything
    no_share_in(everything)
    tmux("kill-server")


@pytest.mark.parametrize(
    ("options", "reason"),
    [
        ({"NO_COLOR": "1"}, "NO_COLOR ist gesetzt"),
        ({"TERM": "dumb"}, "dieses Terminal kann nur Zeilen (TERM=dumb)"),
        ({"LC_ALL": "C"}, "dieses Terminal spricht kein UTF-8"),
    ],
)
def test_styled_steps_aside(options, reason):
    """And says why, in its first line."""
    screen = start(**options)
    screen.sees("[j/n]")
    assert screen.raw.startswith(f"Schlichte Anzeige: {reason}.")
    assert "\x1b" not in screen.raw
