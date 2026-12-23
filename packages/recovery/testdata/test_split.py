"""The ceremony: the cards on the screen are the only thing that remains."""

import itertools
import os
import re
import subprocess
from pathlib import Path

from driver import Reader, printed_lines


def start(which: str, *arguments: str, **options) -> Reader:
    return Reader(os.environ[which], *arguments, **({"TERM": "xterm"} | options))


def combine(shares) -> str:
    return subprocess.run(
        ["ssss-combine", "-t", str(len(shares)), "-q"],
        input="".join(f"{share.split('-', 1)[1]}\n" for share in shares),
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def share_on(card: str, label: str) -> str:
    """Joins the lines of a card again."""
    lines = card.replace("\r", "").split("\n")
    first = next(at for at, line in enumerate(lines) if line.startswith(f"{label}-"))
    share = lines[first]
    for line in lines[first + 1 :]:
        parts = re.fullmatch("([0-9a-f ]+) = [0-9a-f]{2}", line)
        if not parts:
            break
        share += parts[1].replace(" ", "")
    # The box for typing it in has the same lines and groups. The card says
    # what ssss alone needs.
    assert "ssss-combine" in "\n".join(lines[first:])
    assert "\n".join(printed_lines(share)) in "\n".join(lines)
    return share


def left_behind(needles: list[str]) -> list[Path]:
    """Files that hold one of the texts."""
    found = []
    for top in ("/dev/shm", "/tmp", os.environ["HOME"], os.environ["TMPDIR"]):
        for path in Path(top).rglob("*"):
            if path.is_file() and any(n in path.read_text("latin1") for n in needles):
                found.append(path)
    return found


def ceremony(which: str, label: str, total: int, yes: str, card: str, next_: str):
    reader = start(which)
    reader.child.expect(rf"\[{yes}/n\]")
    reader.types(yes)
    reader.sees("Enter")
    reader.types("")
    shares = []
    for number in range(1, total + 1):
        before = len(reader.output())
        reader.sees(card.format(number, total))
        reader.sees(next_)
        share = share_on(reader.output()[before:], label)
        shares.append(share)
        # A no keeps the card on the screen.
        if number == 1:
            reader.types("n")
            reader.sees(next_)
        reader.types(yes)
    reader.child.expect(r"age1[0-9a-z]+")
    recipient = reader.child.match[0]
    assert reader.ends() == 0
    output = reader.output()
    for share in shares:
        assert output.count(printed_lines(share)[1]) == 1
        assert len({len(s) for s in shares}) == 1
    # Everything secret was on the second screen, which keeps no scrollback.
    outside = output[: output.index("\x1b[?1049h")]
    outside += output[output.index("\x1b[?1049l") :]
    assert not any(printed_lines(share)[1] in outside for share in shares)
    assert "AGE-SECRET-KEY" not in output
    return shares, recipient


def test_split_round_trip():
    shares, recipient = ceremony(
        "split", "breakglass", 6, "j", "KARTE {} VON {}", "verglichen?"
    )
    keys = {combine(chosen) for chosen in itertools.combinations(shares, 3)}
    assert len(keys) == 1
    key = keys.pop()
    made = subprocess.run(
        ["age-keygen", "-y"], input=key, capture_output=True, text=True, check=True
    )
    assert made.stdout.strip() == recipient
    assert combine(shares[:2]) != key
    needles = [key, *(share.split("-")[2][:12] for share in shares)]
    needles += [printed_lines(share)[1] for share in shares]
    assert not left_behind(needles)


def test_split_two_of_three():
    shares, _ = ceremony("split_folder", "spare", 3, "y", "CARD {} OF {}", "compared?")
    keys = {combine(chosen) for chosen in itertools.combinations(shares, 2)}
    assert len(keys) == 1
    assert keys.pop().startswith("AGE-SECRET-KEY-1")


def test_split_post_quantum():
    """A longer key, and numbers with two digits."""
    shares, recipient = ceremony(
        "split_post_quantum", "spare", 12, "y", "CARD {} OF {}", "compared?"
    )
    assert shares[0].startswith("spare-01-")
    assert recipient.startswith("age1pq1")
    assert combine(shares[1:]).startswith("AGE-SECRET-KEY-PQ-1")


def test_split_for_printing():
    reader = start("split_folder", "--print")
    reader.sees("[y/n]")
    reader.types("y")
    reader.sees("The cards lie in")
    reader.child.expect(r"/dev/shm/photo-recovery-cards-\d+")
    folder = Path(reader.child.match[0])
    reader.sees("[y/n]")
    cards = sorted(folder.iterdir())
    assert [card.name for card in cards] == ["card-1.pdf", "card-2.pdf", "card-3.pdf"]
    assert folder.stat().st_mode & 0o777 == 0o700
    assert all(card.stat().st_mode & 0o777 == 0o600 for card in cards)
    # Without the black bar on the left.
    crop = ["-layout", "-x", "125", "-y", "0", "-W", "470", "-H", "842"]
    pages = [
        subprocess.run(
            ["pdftotext", *crop, str(card), "-"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        for card in cards
    ]
    assert all(page.count("\f") == 1 for page in pages)
    assert "CARD 2 OF 3" in pages[1]
    # The same on all cards of a set.
    ids = {re.search("id: ([0-9a-f]{8})", page)[1] for page in pages}
    assert len(ids) == 1
    shares = [share_on(re.sub("(?m)^ +", "", page), "spare") for page in pages]
    assert combine(shares[:2]) == combine(shares[1:])
    reader.types("y")
    assert reader.ends() == 0
    assert not folder.exists()
    assert not left_behind([printed_lines(share)[1] for share in shares])
    assert not any(printed_lines(share)[1] in reader.output() for share in shares)


def test_split_interrupted():
    reader = start("split_folder", "--print")
    reader.sees("[y/n]")
    reader.types("y")
    reader.child.expect(r"/dev/shm/photo-recovery-cards-\d+")
    reader.sees("[y/n]")
    reader.child.send("\x03")
    reader.sees("worthless")
    assert reader.ends() == 130
    assert not list(Path("/dev/shm").glob("photo-recovery-cards-*"))


def test_split_refuses_a_terminal_that_remembers():
    reader = start("split_folder", TERM="dumb")
    reader.sees("keeps everything it shows")
    assert reader.ends() == 2
