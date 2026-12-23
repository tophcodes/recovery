"""One card while it is typed, without a display."""

import subprocess

import pytest
from driver import FOLDER, SHARES, printed_lines
from recovery import shares as module
from recovery.shares import Card, combine, rows

LABEL, NUMBER, DIGITS = SHARES[0].split("-")


def new_card(**changed) -> Card:
    layout = {"label": LABEL, "digits": 148, "total": 6}
    layout |= {"groupLength": 4, "groupsPerLine": 6}
    return Card(layout | changed, lambda key, **values: (key, values))


def typed(text: str, **changed) -> Card:
    card = new_card(**changed)
    for character in text:
        card.type(character)
    return card


def test_card_typed_as_printed():
    card = typed("\n".join(printed_lines(SHARES[0])).upper())
    assert card.problem() is None
    assert str(card) == f"1-{DIGITS}"
    assert rows(DIGITS, 4, 6) == printed_lines(SHARES[0])[1:]
    # The number alone is enough, and the dash after it may be missing.
    assert str(typed(NUMBER + DIGITS)) == str(card)
    assert str(typed(SHARES[0])) == str(card)


def test_card_edited_in_the_middle():
    card = typed(f"1-{DIGITS[:30]}{DIGITS[31:]}")
    assert card.problem() == ("share_missing", {"missing": 1, "line": 7, "lines": 7})
    # From the end up to the second line, then to the seventh digit in it.
    for key in ["up"] * 5 + ["home"] + ["right"] * 6:
        card.press(key)
    assert card.cursor == (1, 6)
    card.type(DIGITS[30])
    assert str(card) == f"1-{DIGITS}"
    card.press("backspace")
    card.press("delete")
    assert card.digits == DIGITS[:30] + DIGITS[32:]
    for character in DIGITS[30:32]:
        card.type(character)
    assert str(card) == f"1-{DIGITS}"
    card.press("end")
    assert card.cursor == (1, 23)
    for _ in range(9):
        card.press("up")
    assert card.cursor[0] == -1
    card.press("backspace")
    card.type("4")
    assert card.number == "4"
    assert card.cursor == (0, 0)


@pytest.mark.parametrize(
    "text",
    [
        SHARES[0],
        SHARES[0].upper(),
        f"  {NUMBER}-{DIGITS}\n",
        "\r\n".join(printed_lines(SHARES[0])),
        "KARTE 1 VON 6\n" + "\n".join(printed_lines(SHARES[0])) + "\nid: 12ab",
    ],
)
def test_card_pasted(text):
    card = typed("2-abcdef")
    card.paste(text)
    assert str(card) == f"1-{DIGITS}"
    assert card.problem() is None


def test_card_pasted_in_parts():
    card = typed("1-")
    card.paste(printed_lines(SHARES[0])[1])
    card.paste(" ".join(printed_lines(SHARES[0])[2:]))
    assert str(card) == f"1-{DIGITS}"


def test_card_problems():
    card = typed(f"1-{DIGITS[:25]}O{DIGITS[26:]}")
    assert card.problem() == ("share_character", {"line": 2, "place": 2})
    assert card.wrong() == 25
    assert typed(f"1-{DIGITS}ab").problem() == ("share_too_long", {"count": 2})
    # Input without end is cut off, a whole line after the last digit.
    assert len(typed("1-" + "a" * 999).digits) == 172
    assert typed("1-ä字").digits == "??"
    assert typed(f"9-{DIGITS}").problem()[0] == "share_number_range"
    card = typed(f"1-{DIGITS}")
    card.taken = {1}
    assert card.problem() == ("share_twice", {"number": 1})
    card.clear()
    assert card.problem()[0] == "share_no_number"


def test_card_with_two_digit_numbers():
    label, _, digits = FOLDER[0].split("-")
    card = typed(f"spare-07-{digits}", label=label, total=12)
    assert str(card) == f"7-{digits}"
    card = typed(f"12{digits}", label=label, total=12)
    assert str(card) == f"12-{digits}"


def test_shares_are_no_arguments(monkeypatch):
    """Other users of the computer see the arguments of every process."""
    seen = []
    run = subprocess.run

    def watched(command, **options):
        seen.append(command)
        return run(command, **options)

    monkeypatch.setattr(module.subprocess, "run", watched)
    key = combine([share.split("-", 1)[1] for share in SHARES[:3]])
    assert key.startswith("AGE-SECRET-KEY-1")
    assert seen == [["ssss-combine", "-t", "3", "-q"]]
