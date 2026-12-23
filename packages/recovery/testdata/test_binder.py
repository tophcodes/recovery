"""The binder: pages with everything a card has, and the same cards as rooms."""

import os
import re
import subprocess
from pathlib import Path

import pytest
from test_recovery import start

PRINTED = {
    "binder": [
        "envelope-photos-1-outside",
        "envelope-photos-2-info",
        "envelope-photos-3-letter",
        "handbook-A",
        "handbook-B",
    ],
    "vault": ["heft-P"],
}
WHITE = 255


def pages(part: str) -> list[str]:
    """The text of every page, with single spaces."""
    which = next(name for name, parts in PRINTED.items() if part in parts)
    file = Path(os.environ[f"printed_{which}"], f"{part}.pdf")
    done = subprocess.run(
        ["pdftotext", "-raw", str(file), "-"],
        capture_output=True,
        text=True,
        check=True,
    )
    return [" ".join(page.split()) for page in done.stdout.split("\f")[:-1]]


def test_printed_parts():
    for name, parts in PRINTED.items():
        files = sorted(Path(os.environ[f"printed_{name}"]).iterdir())
        assert [file.stem for file in files] == parts


def test_page_of_every_kind():
    first, fetch, keep, answer, duty = pages("handbook-A")
    assert "What happened to the computer?" in first
    assert "GO ON WITH A-02" in first and "GO ON WITH A-04" in first
    assert "HANDBOOK A · PHOTOS" in first and "PAGE 1 / 1" in first
    assert "WARNING" in fetch and "DONE → A-03" in fetch
    assert "Help: someone who has restored a backup before" in fetch
    # A fact of the configuration.
    assert "The photos were in /home/someone/photos" in keep
    assert "@" not in keep
    assert "One piece of a key." in answer and "SEE A-02" in answer
    assert "MAINTENANCE: EVERY 365 DAYS" in duty
    assert "The seal of the envelope is broken" in duty
    assert "WARNING" in pages("handbook-B")[0]
    german = pages("heft-P")
    assert "WEITER MIT P-02" in german[0]
    assert "WARNUNG" in german[1]


def test_envelope_reveals_only_rules():
    outside = pages("envelope-photos-1-outside")
    halt, letter = pages("envelope-photos-3-letter")
    [info] = pages("envelope-photos-2-info")
    assert "OPEN WHEN" in outside[0]
    assert "OPEN ONLY WHEN" in halt
    assert "GO ON" in info and "STOP" in info
    assert "DONE → A-01" in letter
    # Every part of the envelope has the same identifier.
    ids = {
        re.search(r"\b[0-9a-f]{8}\b", page)[0]
        for page in (*outside, halt, info, letter)
        if re.search(r"\b[0-9a-f]{8}\b", page)
    }
    assert len(ids) == 1


@pytest.mark.parametrize("name", PRINTED)
def test_pages_need_one_bit(name, tmp_path):
    """No shade of grey, so a cheap printer loses nothing."""
    for file in Path(os.environ[f"printed_{name}"]).iterdir():
        command = ["pdftoppm", "-gray", "-r", "60", "-aa", "no", "-aaVector", "no"]
        subprocess.run([*command, str(file), str(tmp_path / file.stem)], check=True)
    pictures = list(tmp_path.iterdir())
    assert pictures
    for picture in pictures:
        kind, size, most, data = picture.read_bytes().split(b"\n", 3)
        assert (kind, most) == (b"P5", b"255")
        columns, lines = map(int, size.split())
        assert len(data) == columns * lines
        assert set(data) == {0, WHITE}, picture.name
        assert 0.02 < data.count(0) / len(data) < 0.6, picture.name


def test_card_is_a_room_and_a_page():
    """The same words on both, from one file."""
    reader = start("binder")
    reader.sees("Do you want to begin?")
    reader.types("y")
    reader.sees("What happened?")
    reader.types("2")
    said = []
    for card, title, exit in (
        ("B-01", "Where does the water come from?", "1"),
        ("B-02", "Shut off the water", None),
    ):
        reader.sees(f"{card} {title}")
        if exit:
            reader.types(exit)
        said.append(title)
    reader.sees("[y/n]")
    reader.types("y")
    reader.sees("[y/n]")
    reader.types("y")
    reader.sees("Nothing fits? Ask: the neighbours, or a plumber")
    said += [
        "Water and electricity: stay out of the room",
        "Close the main valve.",
        "Open the lowest tap",
        "the neighbours, or a plumber",
        "From a pipe, a tap or a machine",
        "Nothing runs any more",
    ]
    reader.sees("Nothing runs any more")
    screen = " ".join(reader.output().split())
    paper = " ".join(pages("handbook-B"))
    for words in said:
        assert words in screen, words
        assert words in paper, words


def test_card_runs_the_step_it_explains():
    """On paper the steps by hand, on the screen the program does them."""
    reader = start("binder")
    reader.sees("Do you want to begin?")
    reader.types("y")
    reader.sees("What happened?")
    reader.types("1")
    reader.sees("A-01 What happened to the computer?")
    reader.types("1")
    reader.sees("Card 1 of 2")
    assert "ssss-combine" not in reader.output()
    assert "ssss-combine -t 2" in pages("handbook-A")[1]
