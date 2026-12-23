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


def printed_lines(share: str) -> list[str]:
    """The share as its card shows it, in lines of 27 characters."""
    return re.findall(".{1,27}", share)


class Reader:
    def __init__(self, program: str, *arguments: str, delay: float = 0, **options):
        self.log = io.StringIO()
        self.card = "Karte {} von 3"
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

    def shares(self, shares=None) -> None:
        for position, share in enumerate(shares or SHARES[:3], 1):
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
