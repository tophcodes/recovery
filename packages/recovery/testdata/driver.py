"""Runs the program in a pseudo-terminal and types like a reader."""

import io
import os
import re
import subprocess
from pathlib import Path

import pexpect

HERE = Path(__file__).parent
SHARES = (HERE / "shares.txt").read_text().split()
OTHER = (HERE / "other-shares.txt").read_text().split()
FOLDER = (HERE / "folder-shares.txt").read_text().split()


def check_of(number: int, line: int, digits: str) -> str:
    """The check characters by long division, apart from the program's own way."""
    rest = int(f"{number:02x}{line:02x}{digits}00", 16)
    for bit in range(rest.bit_length() - 1, 7, -1):
        if rest >> bit & 1:
            rest ^= 0x12F << (bit - 8)
    return f"{rest:02x}"


def raw_lines(share: str) -> list[str]:
    """The share on a card without check characters: 6 groups of 4 a line."""
    label, digits = share.rsplit("-", 1)
    lines = re.findall(".{1,24}", digits)
    return [f"{label}-", *(" ".join(re.findall(".{1,4}", line)) for line in lines)]


def printed_lines(share: str) -> list[str]:
    """The share as its card shows it, with two check characters in each line."""
    number = int(share.split("-")[1])
    label, *lines = raw_lines(share)
    checks = (
        check_of(number, at, line.replace(" ", "")) for at, line in enumerate(lines, 1)
    )
    return [label, *(f"{a:<29} = {b}" for a, b in zip(lines, checks, strict=True))]


class Reader:
    def __init__(self, program: str, *arguments: str, delay: float = 0, **options):
        self.log = io.StringIO()
        self.card = "Karte {} von 3"
        self.check = "Stimmt alles?"
        self.child = pexpect.spawn(
            program,
            list(arguments),
            encoding="utf-8",
            timeout=20,
            echo=False,
            dimensions=(24, 80),
            env=os.environ | {"LC_ALL": "C.UTF-8"} | options,
        )
        self.child.logfile_read = self.log
        self.child.delaybeforesend = delay or None

    def sees(self, text: str) -> None:
        """Waits for the text, wherever the display breaks its lines."""
        self.child.expect(r"\s+".join(map(re.escape, text.split())))

    def types(self, text: str, end: str = "\r") -> None:
        self.child.send(text + end)

    def types_share(self, share: str) -> None:
        for line in printed_lines(share):
            self.types(line)
        self.sees(self.check)
        self.types("")

    def shares(self, shares=None) -> None:
        self.shares_from(1, shares or SHARES[:3])

    def shares_from(self, first: int, shares: list[str]) -> None:
        for position, share in enumerate(shares, first):
            self.sees(self.card.format(position))
            self.types_share(share)

    def address(self) -> str:
        self.sees("DER TRESOR IST OFFEN: ")
        self.child.expect(r"https://localhost:\d+")
        return self.child.match[0]

    def output(self) -> str:
        return self.log.getvalue()

    def ends(self) -> int:
        self.child.expect(pexpect.EOF)
        self.child.close()
        return self.child.exitstatus


def login(address: str) -> str:
    """What the web page would show after the master password."""
    return subprocess.run(
        ["node", HERE / "login.mjs", address],
        env=os.environ | {"NODE_TLS_REJECT_UNAUTHORIZED": "0", "NODE_NO_WARNINGS": "1"},
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
