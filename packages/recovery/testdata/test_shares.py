"""One card while it is typed, without a display."""

import itertools
import subprocess

import pytest
from driver import FOLDER, SHARES, check_of, printed_lines, raw_lines
from recovery import shares as module
from recovery.shares import Card, check, combine

LABEL, NUMBER, DIGITS = SHARES[0].split("-")
PRINTED = printed_lines(SHARES[0])
# What gets typed into the lines, without what sets it apart.
TYPED = "".join(PRINTED[1:]).replace(" ", "").replace("=", "")


def new_card(**changed) -> Card:
    layout = {"label": LABEL, "digits": 148, "total": 6, "checkCharacters": True}
    layout |= {"groupLength": 4, "groupsPerLine": 6}
    return Card(layout | changed, lambda key, **values: (key, values))


def typed(text: str, **changed) -> Card:
    card = new_card(**changed)
    for character in text:
        card.type(character)
    return card


# --- the check characters


def flipped(digits: str, at: int, difference: int) -> str:
    return digits[:at] + f"{int(digits[at], 16) ^ difference:x}" + digits[at + 1 :]


def swapped(text: str, at: int) -> str:
    return text[:at] + text[at + 1] + text[at] + text[at + 2 :]


def test_check_is_a_crc():
    """Same result as a division, and linear: whether a mistake is found
    depends on the mistake alone. So the next test holds for all digits."""
    for number, line in itertools.product((1, 6, 99), (1, 7, 78)):
        for start in range(0, 120, 7):
            for length in range(1, 32):
                digits = DIGITS[start : start + length]
                assert check(number, line, digits) == check_of(number, line, digits)
    zero = int(check(3, 2, "0" * 24), 16)
    for a, b in itertools.combinations([share[-24:] for share in SHARES], 2):
        both = f"{int(a, 16) ^ int(b, 16):024x}"
        parts = int(check(3, 2, a), 16) ^ int(check(3, 2, b), 16)
        assert int(check(3, 2, both), 16) == parts ^ zero


def test_check_finds_every_wrong_digit_and_swap():
    """Every place, every other digit, every pair, in lines of every length."""
    for length in range(1, 37):
        # All sixteen digits come up, also next to each other.
        for digits in (DIGITS[:length], "0123456789abcdef"[::-1] * 3):
            digits = digits[:length]
            right = check(1, 1, digits)
            for at, difference in itertools.product(range(length), range(1, 16)):
                assert check(1, 1, flipped(digits, at, difference)) != right
    # A swap changes two neighbours by the same difference.
    for length in range(2, 37):
        for at, difference in itertools.product(range(length - 1), range(1, 16)):
            wrong = flipped(flipped("0" * length, at, difference), at + 1, difference)
            assert check(1, 1, wrong) != check(1, 1, "0" * length)
    # The same across the border to the check characters, for all digit pairs.
    for last, line in itertools.product("0123456789abcdef", range(1, 40)):
        text = DIGITS[:23] + last
        text += check(1, line, text)
        for at in range(len(text) - 1):
            wrong = swapped(text, at)
            if wrong != text:
                assert check(1, line, wrong[:-2]) != wrong[-2:]


def test_check_finds_moved_lines():
    """The right digits in another line, or on another card."""
    for digits in (DIGITS[:24], "0" * 24, DIGITS[-4:]):
        for number in range(1, 100):
            checks = {check(number, line, digits) for line in range(1, 100)}
            assert len(checks) == 99
        for line in range(1, 100):
            checks = {check(number, line, digits) for number in range(1, 100)}
            assert len(checks) == 99


# --- the card


def test_card_typed_as_printed():
    card = typed("\n".join(PRINTED).upper())
    assert card.problem() is None
    # Only the digits go to ssss.
    assert str(card) == f"1-{DIGITS}"
    assert [card.row(line).rstrip() for line in range(7)] == PRINTED[1:]
    # The number alone is enough, and what sets things apart may be missing.
    assert str(typed(NUMBER + TYPED)) == str(card)
    assert module.printed(card.layout, SHARES[0]) == PRINTED


def test_card_without_check_characters():
    card = typed(SHARES[0], checkCharacters=False)
    assert card.problem() is None
    assert str(card) == f"1-{DIGITS}"
    assert [card.row(line).rstrip() for line in range(7)] == raw_lines(SHARES[0])[1:]
    assert module.printed(card.layout, SHARES[0]) == raw_lines(SHARES[0])
    # A card with them can still be pasted.
    card.paste("\n".join(PRINTED))
    assert card.problem() is None
    assert str(card) == f"1-{DIGITS}"


def test_card_wrong_line():
    """A plausible mistake: every character is one that cards have."""
    at = 2 * 26 + 5
    other = "6" if TYPED[at] != "6" else "b"
    wrong = TYPED[:at] + other + TYPED[at + 1 :]
    # Not before the line is full.
    assert typed(NUMBER + wrong[: 3 * 26 - 1]).bad_lines() == []
    for text in (wrong[: 3 * 26], wrong):
        card = typed(NUMBER + text)
        assert card.bad_lines() == [2]
        assert card.problem() == ("share_line_wrong", {"line": 3})
    for key in ["up"] * 4 + ["home"] + ["right"] * 5 + ["delete"]:
        card.press(key)
    card.type(TYPED[at])
    assert card.problem() is None
    # The check characters themselves can be mistyped too.
    card = typed(NUMBER + TYPED[:24] + TYPED[25] + TYPED[24] + TYPED[26:])
    assert card.bad_lines() == [0]


def test_card_swapped_lines():
    lines = [TYPED[at : at + 26] for at in range(0, len(TYPED), 26)]
    lines[1], lines[4] = lines[4], lines[1]
    assert typed(NUMBER + "".join(lines)).bad_lines() == [1, 4]


def test_card_line_from_another_card():
    lines = [*PRINTED]
    lines[3] = printed_lines(SHARES[1])[3]
    assert typed("\n".join(lines)).problem() == ("share_line_wrong", {"line": 3})


def test_card_wrong_number():
    """No line matches then, so the reader has to look at the number too."""
    for length in (26, len(TYPED)):
        card = typed("2" + TYPED[:length])
        assert card.problem() == ("share_line_or_number", {"line": 1, "number": 2})
    card.taken = {2}
    assert card.problem() == ("share_twice", {"number": 2})


def test_card_edited_in_the_middle():
    card = typed(NUMBER + TYPED[:32] + TYPED[33:])
    # A digit is missing, so the lines from there on do not match.
    assert card.problem() == ("share_line_wrong", {"line": 2})
    for key in ["up"] * 5 + ["home"] + ["right"] * 6:
        card.press(key)
    assert card.cursor == (1, 6)
    card.type(TYPED[32])
    assert str(card) == f"1-{DIGITS}"
    card.press("backspace")
    card.press("delete")
    assert card.typed == TYPED[:32] + TYPED[34:]
    for character in TYPED[32:34]:
        card.type(character)
    assert card.problem() is None
    card.press("end")
    assert card.cursor == (1, 25)
    for _ in range(9):
        card.press("up")
    assert card.cursor[0] == -1
    card.press("backspace")
    card.type("4")
    assert card.number == "4"
    assert card.cursor == (0, 0)


@pytest.mark.parametrize("ends", ["", "\nid: 12ab", "\n\nAdd this: cafe"])
@pytest.mark.parametrize(
    "text",
    [
        "\n".join(PRINTED),
        "\r".join(PRINTED).upper(),
        NUMBER + "-" + TYPED,
        SHARES[0],
        SHARES[0].upper(),
        f"  {NUMBER}-{DIGITS}\n",
        "\r\n".join(raw_lines(SHARES[0])),
        "KARTE 1 VON 6\n" + "\n".join(PRINTED),
    ],
)
def test_card_pasted(text, ends):
    card = typed("2-abcdef")
    card.paste(text + ends)
    assert card.problem() is None
    assert str(card) == f"1-{DIGITS}"


def test_card_pasted_wrongly():
    """A wrong character in either form stays in, to be corrected."""
    card = new_card()
    card.paste("\n".join([*PRINTED[:3], "o" + PRINTED[3][1:], *PRINTED[4:]]))
    assert card.problem()[1] == {"line": 3, "place": 1}
    assert len(card.typed) == len(TYPED)
    card.paste(SHARES[0][:-1] + "o")
    assert card.problem()[1] == {"line": 7, "place": 4}
    # Emptied, it expects the check characters again.
    card.clear()
    for character in NUMBER + TYPED:
        card.type(character)
    assert card.problem() is None


def test_card_pasted_in_parts():
    card = typed("1-")
    card.paste(PRINTED[1])
    card.paste(" ".join(PRINTED[2:]))
    assert str(card) == f"1-{DIGITS}"


def test_card_problems():
    card = typed(f"1-{TYPED[:27]}O{TYPED[28:]}")
    assert card.problem() == ("share_character", {"line": 2, "place": 2})
    assert card.wrong() == 27
    assert typed(f"1-{TYPED}ab").problem() == ("share_too_long", {"count": 2})
    assert typed(f"1-{TYPED[:-3]}").problem() == (
        "share_missing",
        {"missing": 3, "line": 7, "lines": 7},
    )
    # Input without end is cut off, a whole line after the last character.
    assert len(typed("1-" + "a" * 999).typed) == len(TYPED) + 26
    assert typed("1-ä字").typed == "??"
    assert typed(f"9-{TYPED}").problem()[0] == "share_number_range"
    card = typed(f"1-{TYPED}")
    card.taken = {1}
    assert card.problem() == ("share_twice", {"number": 1})
    card.clear()
    assert card.problem()[0] == "share_no_number"


def test_card_with_a_surplus():
    """It stands in a line of its own, and the cursor gets there and back."""
    card = typed(NUMBER + TYPED + "abcdef0123")
    assert card.shown_lines == 8
    assert card.line(7) == "abcdef0123"
    assert card.cursor == (7, 10)
    card.press("up")
    assert card.cursor == (6, 5)
    card.press("down")
    assert card.cursor == (7, 5)
    card.press("home")
    assert card.cursor == (7, 0)
    card.press("end")
    assert card.cursor == (7, 10)
    for _ in range(10):
        card.press("backspace")
    assert card.problem() is None
    assert card.cursor == (6, 6)


def test_card_with_two_digit_numbers():
    share = "spare-07-" + FOLDER[0].split("-")[2]
    card = typed("\n".join(printed_lines(share)), label="spare", total=12)
    assert card.problem() is None
    assert str(card) == f"7-{share.split('-')[2]}"
    share = share.replace("-07-", "-12-")
    card = typed("".join(printed_lines(share))[6:], label="spare", total=12)
    assert str(card) == f"12-{share.split('-')[2]}"


def test_shares_are_no_arguments(monkeypatch):
    """Other users of the computer see the arguments of every process."""
    seen = []
    run = subprocess.run

    def watched(command, **options):
        seen.append((command, options["input"].decode()))
        return run(command, **options)

    monkeypatch.setattr(module.subprocess, "run", watched)
    cards = []
    for share in SHARES[:3]:
        card = new_card()
        card.paste("\n".join(printed_lines(share)))
        cards.append(str(card))
    assert combine(cards).startswith("AGE-SECRET-KEY-1")
    # ssss gets the bare shares, and gets them through the pipe.
    bare = "".join(share.split("-", 1)[1] + "\n" for share in SHARES[:3])
    assert seen == [(["ssss-combine", "-t", "3", "-q"], bare)]
