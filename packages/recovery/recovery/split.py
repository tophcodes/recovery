"""Makes a new age key and splits it into shares, each shown once.

Key and shares only pass through pipes. With --print the cards lie in a
directory in memory until the reader has printed them.
"""

import argparse
import hashlib
import itertools
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import textwrap
import time
from pathlib import Path

from .keyboard import Keyboard
from .plain import Plain
from .shares import combine, printed
from .texts import Texts

# With many shares, testing every combination would take minutes.
MOST_TESTS = 200


class Failed(Exception):
    """The ceremony stops, and no share may be used."""


class Ceremony:
    def __init__(self, config: dict, texts: Texts, ui: Plain, cards: Path | None):
        self.shares = config["shares"]
        self.typst = config["typst"]
        self.texts = texts
        self.ui = ui
        self.cards = cards

    def run(self) -> None:
        ui, texts = self.ui, self.texts
        for key in ("split_intro", "split_machine", "split_memory"):
            ui.say(texts(key))
        if self.cards:
            ui.say(texts("split_print_memory", folder=self.cards))
        self.warn_swap()
        if not ui.confirm(texts("split_question")):
            ui.say(texts("split_no"))
            return
        key, recipient = self.make_key()
        # The same on every card of a set, and no secret.
        set_id = hashlib.sha256(recipient.encode()).hexdigest()[:8]
        shares = self.split(key)
        tests = self.test(key, recipient, shares)
        ui.say(texts("split_checked", count=tests))
        if self.cards:
            self.print_cards(shares, set_id)
        else:
            self.show_cards([self.card(*card, set_id) for card in enumerate(shares, 1)])
        ui.say(texts("split_done", id=set_id))
        ui.say(texts("split_recipient"))
        ui.show(recipient)
        if self.shares["keyType"] == "post-quantum":
            ui.warn(texts("split_post_quantum"))

    def warn_swap(self) -> None:
        try:
            areas = Path("/proc/swaps").read_text().splitlines()[1:]
        except OSError:
            self.ui.warn(self.texts("split_swap_unknown"))
            return
        # A swap area in compressed memory never reaches a disk.
        places = [a.split()[0] for a in areas if not a.startswith("/dev/zram")]
        if places:
            self.ui.warn(self.texts("split_swap", places=", ".join(places)))

    def tool(self, *command: str, text: str = "") -> str:
        done = subprocess.run(
            command, check=False, input=text, capture_output=True, text=True
        )
        if done.returncode:
            raise Failed(self.texts("split_failed", tool=command[0]))
        return done.stdout

    def make_key(self) -> tuple[str, str]:
        post_quantum = self.shares["keyType"] == "post-quantum"
        # age-keygen makes post-quantum keys by default since 1.3.
        made = self.tool("age-keygen", f"-pq={str(post_quantum).lower()}")
        # The comment lines would not fit into the 128 characters ssss takes.
        lines = [line for line in made.splitlines() if not line.startswith("#")]
        if len(lines) != 1 or len(lines[0]) * 2 != self.shares["digits"]:
            raise Failed(self.texts("split_failed", tool="age-keygen"))
        return lines[0], self.tool("age-keygen", "-y", text=lines[0]).strip()

    def split(self, key: str) -> list[str]:
        numbers = self.shares
        command = ["ssss-split", "-q", "-w", numbers["label"]]
        command += ["-t", str(numbers["threshold"]), "-n", str(numbers["total"])]
        shares = self.tool(*command, text=key).split()
        form = rf"{numbers['label']}-\d+-[0-9a-f]{{{numbers['digits']}}}"
        if len(shares) != numbers["total"] or not all(
            re.fullmatch(form, share) for share in shares
        ):
            raise Failed(self.texts("split_failed", tool="ssss-split"))
        return shares

    def test(self, key: str, recipient: str, shares: list[str]) -> int:
        """Rebuilds the key like the recovery program and opens a file with it."""
        bare = [share.split("-", 1)[1] for share in shares]
        combinations = itertools.combinations(bare, self.shares["threshold"])
        count = 0
        for chosen in itertools.islice(combinations, MOST_TESTS):
            if combine(list(chosen)) != key:
                raise Failed(self.texts("split_check_failed"))
            count += 1
        # The combinations above may all contain the first share.
        if combine(bare[-self.shares["threshold"] :]) != key:
            raise Failed(self.texts("split_check_failed"))
        # The probe is encrypted, so it may lie in a pipe; the key goes in by
        # another one and never becomes a file.
        probe = self.tool("age", "-a", "-r", recipient, text="probe")
        reading, writing = os.pipe()
        os.write(writing, f"{key}\n".encode())
        os.close(writing)
        try:
            opened = subprocess.run(
                ["age", "-d", "-i", f"/dev/fd/{reading}"],
                check=False,
                input=probe,
                capture_output=True,
                text=True,
                pass_fds=[reading],
            )
        finally:
            os.close(reading)
        if opened.stdout != "probe":
            raise Failed(self.texts("split_check_failed"))
        return count

    def card(self, number: int, share: str, set_id: str) -> str:
        lines = [
            self.texts("split_card", number=number),
            self.texts("split_card_scheme", id=set_id),
            "",
            *printed(self.shares, share),
        ]
        if self.shares["checkCharacters"]:
            lines += ["", *textwrap.wrap(self.texts("split_card_check"), 60)]
        if self.shares["cardText"]:
            lines += ["", *self.shares["cardText"]]
        return "\n".join(lines) + "\n"

    def show_cards(self, cards: list[str]) -> None:
        ui, texts = self.ui, self.texts
        ui.say(texts("split_begin"))
        ui.pause()
        # The second screen of a terminal keeps no scrollback.
        sys.stdout.write("\x1b[?1049h")
        try:
            for card in cards:
                sys.stdout.write("\x1b[2J\x1b[H")
                ui.show(card)
                while not ui.confirm(texts("split_card_next")):
                    pass
        finally:
            sys.stdout.write("\x1b[2J\x1b[H\x1b[?1049l")
            sys.stdout.flush()

    def page(self, number: int, share: str, set_id: str) -> str:
        """The Typst source of a card. It goes in by a pipe, since other
        programs can read arguments."""
        texts, checked = self.texts, self.shares["checkCharacters"]
        card = {
            "number": number,
            "title": texts("split_card", number=number),
            "scheme": texts("split_card_scheme", id=set_id),
            "share": printed(self.shares, share),
            "note": texts("split_card_check") if checked else "",
            "text": self.shares["cardText"],
            "id": set_id,
            "date": time.strftime(texts("paper_date")),
        }
        data = json.dumps(card, ensure_ascii=False)
        data = data.replace("\\", "\\\\").replace('"', '\\"')
        return f'#import "/share.typ": card\n#card(json(bytes("{data}")))\n'

    def print_cards(self, shares: list[str], set_id: str) -> None:
        ui, texts = self.ui, self.texts
        self.cards.mkdir(mode=0o700)
        try:
            for number, share in enumerate(shares, 1):
                path = self.cards / f"card-{number:0{len(str(len(shares)))}}.pdf"
                path.touch(mode=0o600)
                page = self.page(number, share, set_id)
                self.tool(*self.typst, "-", str(path), text=page)
            ui.say(texts("split_printed", folder=self.cards))
            while not ui.confirm(texts("split_print_done")):
                pass
        finally:
            shutil.rmtree(self.cards)


def memory_directory(name: str) -> Path | None:
    """A new directory name in memory, or None on a system without one."""
    try:
        mounts = Path("/proc/mounts").read_text().splitlines()
    except OSError:
        return None
    in_memory = any(line.split()[1:3] == ["/dev/shm", "tmpfs"] for line in mounts)
    if not in_memory or not os.access("/dev/shm", os.W_OK):
        return None
    return Path("/dev/shm", f"{name}-cards-{os.getpid()}")


def main() -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--config", type=Path, required=True, help=argparse.SUPPRESS)
    config = json.loads(parser.parse_known_args()[0].config.read_text())
    shares = config["shares"]
    texts = Texts(config["texts"], threshold=shares["threshold"], total=shares["total"])
    parser = argparse.ArgumentParser(prog=f"{config['name']}-split", parents=[parser])
    parser.add_argument("--print", action="store_true", help=texts("help_print"))
    options = parser.parse_args()
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        print(texts("terminal_needed"), file=sys.stderr)
        return 2
    if os.environ.get("TERM", "dumb") in ("dumb", "unknown", ""):
        print(texts("split_terminal"), file=sys.stderr)
        return 2
    cards = None
    if options.print:
        cards = memory_directory(config["name"])
        if not cards:
            print(texts("split_no_memory"), file=sys.stderr)
            return 2

    def leave(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGHUP, leave)
    signal.signal(signal.SIGTERM, leave)
    with Keyboard() as keyboard:
        ui = Plain(keyboard, texts)
        try:
            Ceremony(config, texts, ui, cards).run()
        except Failed as failure:
            ui.warn(str(failure))
            return 1
        except KeyboardInterrupt:
            ui.say(texts("split_interrupted"))
            return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
