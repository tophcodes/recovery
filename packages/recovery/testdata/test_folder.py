"""The folder example: two of three shares, English, no vault, no repository.
And the same with every kind of step that the examples leave out."""

import os
from pathlib import Path

from driver import FOLDER, Reader
from screen import Screen
from test_recovery import no_share_in, work


def start(which: str) -> Reader:
    reader = Reader(os.environ[which], "--plain", "--directory", str(work()))
    reader.card = "Card {} of 2"
    reader.check = "Is everything right?"
    return reader


def enter(reader: Reader) -> None:
    reader.sees("Do you want to begin? [y/n]")
    reader.types("y")
    reader.sees("quit:")
    reader.types("1")
    reader.sees("1 Get the cards ready.")
    reader.sees("quit:")
    reader.types("1")


def test_folder_whole_way():
    reader = start("photos")
    enter(reader)
    assert "You need 2 share cards." in reader.output()
    reader.sees("Number of the card, after spare:")
    # The label of these cards is another one.
    reader.types("breakglass-1-12")
    reader.sees("The cards go from 1 to 3.")
    reader.types_share(FOLDER[2])
    reader.shares_from(2, [FOLDER[0]])
    reader.sees("Photos lies in")
    reader.sees("1 Photos: show the folder")
    reader.sees("4 Quit and clean up")
    reader.types("2")
    reader.sees("ID of your read access: test-read-only.")
    reader.sees("Photos: 1 in total, newest from 2026-01-02")
    reader.types("4")
    reader.sees("nothing to disk yet (item 3)")
    reader.types("n")
    reader.sees("4 Quit and clean up")
    reader.types("3")
    reader.sees("Saved in")
    saved = Path(os.environ["HOME"], "rescued", "photos")
    reader.sees("4 Quit and clean up")
    assert (saved / "note.txt").read_text() == "a note\n"
    assert (saved / "2025" / "one.jpg").exists()
    reader.types("4")
    reader.sees("Delete all of it?")
    reader.types("y")
    reader.sees("Deleted.")
    assert reader.ends() == 0
    assert not work().exists()
    no_share_in(reader.output().split("The key is there.")[1])
    assert "AGE-SECRET" not in reader.output()


def test_every_kind_of_step():
    reader = start("steps")
    enter(reader)
    reader.shares(FOLDER[:2])
    reader.sees("Are you alone?")
    reader.types("n")
    reader.sees("What now? Come back alone.")
    reader.sees("3 Quit")
    reader.sees("quit:")
    reader.types("3")
    assert reader.ends() == 1
    reader = start("steps")
    enter(reader)
    reader.sees("Continue there?")
    reader.types("y")
    reader.sees("Are you alone?")
    reader.types("y")
    reader.sees("Read this first.")
    reader.types("")
    reader.sees("ATTENTION: The newest backup is older than 1 days, from 2026-01-02")
    reader.types("")
    reader.sees("Counting: done.")
    reader.sees("found: a note")
    reader.sees("15")
    reader.types("")
    reader.sees("Broken: failed.")
    reader.sees("What now? Never mind that one.")
    reader.types("")
    reader.sees("Backup lies in")
    assert (work() / "data" / "album" / "note.txt").exists()


def test_own_sprites_and_title():
    screen = Screen(os.environ["steps"], "--directory", str(work()))
    screen.begins("Everything is gone")
    screen.sees("Replaced greeting.")
    screen.sees("(oo)")
    assert screen.page.display[0].startswith(" PHOTO RECOVERY ")
    screen.types("\r")
    screen.card, screen.full = "Card {} of 2", "Complete"
    for position, share in enumerate(FOLDER[:2], 1):
        screen.types_share(position, share)
    screen.sees("Are you alone?")
    screen.types("y")
    screen.sees("Hello from a step.")
    screen.types("\r")
    screen.sees("is older than 1 days")
    # No sprite beside a warning, but the way.
    screen.sees("□ Broken")
    assert "(oo)" not in screen.text
    no_share_in(" ".join(screen.page.display))
