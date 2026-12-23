"""Refuses a recording that shows more than test data.

check_recording.py CAST GIF. It lists what may appear, so nothing private has
to be written down here.
"""

import json
import re
import sys
from pathlib import Path

import pyte

ALLOWED = {
    r"[\w.+-]+@[\w.-]+": {"test@example.com"},
    r"https?://([\w.-]+)": {"localhost"},
    r"\b(?:\d{1,3}\.){3}\d{1,3}\b": {"127.0.0.1"},
    r"/(?:home|Users|root)\b[^\s\"]*": set(),
    r"\b[\w-]+\.(?:com|net|org|de|dev|so|io|eu|ts\.net)\b": {"example.com"},
}


HERE = Path(__file__).parent
SHARES = (HERE / "shares.txt").read_text().split()


def only_test_shares(events: list) -> None:
    """Follows the typing of the cards, with room for one mistake in a line."""
    digits = " ".join(share.split("-")[2] for share in SHARES)
    page = pyte.Screen(80, 24)
    stream = pyte.Stream(page)
    seen = 0
    for _, kind, text in events:
        if kind != "o":
            continue
        stream.feed(text)
        for line in page.display:
            for run in re.findall(r"[0-9a-f](?: ?[0-9a-f]){7,}", line):
                run = run.replace(" ", "")
                parts = [run[at : at + 8] for at in range(len(run) - 7)]
                foreign = sum(part not in digits for part in parts)
                assert foreign <= 8, "a share that is no test data"
                seen += len(parts) - foreign
    assert seen, "no card was typed"


def main() -> None:
    cast, picture = map(Path, sys.argv[1:])
    header, *events = map(json.loads, cast.read_text().splitlines())
    shown = "".join(event[2] for event in events if event[1] == "o")
    # Escape sequences split a word that the terminal shows in one piece.
    shown = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", shown)
    for text in (shown, json.dumps(header)):
        for pattern, allowed in ALLOWED.items():
            found = {match[0] for match in re.finditer(pattern, text)}
            if "(" in pattern and pattern.startswith("https"):
                found = set(re.findall(pattern, text))
            assert found <= allowed, f"not test data: {found - allowed}"
    only_test_shares(events)
    seconds = sum(min(event[0], header.get("idle_time_limit", 99)) for event in events)
    assert seconds < 60, f"{seconds:.0f} seconds are too long"
    assert picture.stat().st_size < 1_000_000, "the picture is too large"
    print(f"{seconds:.0f} seconds, {picture.stat().st_size // 1000} kB")


main()
