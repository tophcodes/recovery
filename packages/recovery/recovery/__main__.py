import argparse
import json
import os
import signal
import sys
from pathlib import Path

from .core import Problem, Recovery, default_directory
from .flow import Flow
from .keyboard import Keyboard
from .leaving import WantsPlain
from .plain import Plain
from .soot import Sprites
from .styled import Styled
from .texts import Texts


def speaks_utf8() -> bool:
    names = (os.environ.get(name) for name in ("LC_ALL", "LC_CTYPE", "LANG"))
    return "utf" in next((name for name in names if name), "").lower()


def plain_reason(texts: Texts, asked: bool) -> str | None:
    """Why there are only lines of text, or None. A small window is no reason."""
    terminal = os.environ.get("TERM", "")
    if asked:
        return texts("plain_asked")
    if not speaks_utf8():
        return texts("plain_utf8")
    if terminal in ("dumb", "unknown", ""):
        return texts("plain_dumb", term=terminal or "-")
    if "NO_COLOR" in os.environ:
        return texts("plain_colour")
    return None


def main(styled=Styled, lines=Plain, story=Flow) -> int:
    """Runs the program with the classes for display and flow."""
    # The configuration comes first, because it holds the words of the help.
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--config", type=Path, required=True, help=argparse.SUPPRESS)
    config = json.loads(parser.parse_known_args()[0].config.read_text())
    shares = config["shares"]
    texts = Texts(config["texts"], threshold=shares["threshold"], total=shares["total"])
    parser = argparse.ArgumentParser(prog=config["name"], parents=[parser])
    parser.add_argument("--access", type=Path, required=True, help=argparse.SUPPRESS)
    parser.add_argument(
        "--directory",
        type=Path,
        default=default_directory(config["name"]),
        help=texts("help_directory"),
    )
    parser.add_argument("--plain", action="store_true", help=texts("help_plain"))
    options = parser.parse_args()
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        print(texts("terminal_needed"), file=sys.stderr)
        return 2

    sys.stdout.reconfigure(encoding="utf-8")
    core = Recovery(config, texts, options.access, options.directory)

    # A closed window must not leave the vault running.
    def leave(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGHUP, leave)
    signal.signal(signal.SIGTERM, leave)

    with Keyboard() as keyboard:
        plain = lines(keyboard, texts, ascii_only=not speaks_utf8())
        reason = plain_reason(texts, options.plain)
        ui = plain
        if reason:
            plain.say(texts("plain_because", reason=reason))
        else:
            wanted = config["sprites"]
            sprites = Sprites(wanted["frames"]) if wanted["enable"] else None
            ui = styled(keyboard, texts, config["title"], sprites, wanted["motion"])
        flow = story(config, texts, core, ui)
        code, problem = 0, None
        try:
            try:
                flow.run()
            except WantsPlain:
                ui.close()
                ui = flow.ui = plain
                flow.run()
        except Problem as raised:
            code, problem = 1, raised
        except KeyboardInterrupt:
            code = 130
            flow.farewell = texts("interrupted" if core.started else "left")
        finally:
            core.stop_vault()
            ui.close()
        # Stays on the terminal, whatever the display did.
        if problem:
            plain.problem(str(problem), problem.advice, problem.detail)
        elif flow.farewell:
            plain.say(flow.farewell)
    return code


if __name__ == "__main__":
    sys.exit(main())
