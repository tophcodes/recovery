import argparse
import json
import os
import signal
import sys
from pathlib import Path

from .core import Problem, Recovery, default_directory
from .flow import Flow, step_titles
from .keyboard import Keyboard
from .plain import Plain
from .soot import Sprites
from .styled import COLUMNS, LINES, Styled
from .texts import Texts


def speaks_utf8() -> bool:
    names = (os.environ.get(name) for name in ("LC_ALL", "LC_CTYPE", "LANG"))
    return "utf" in next((name for name in names if name), "").lower()


def fits_styled() -> bool:
    size = os.get_terminal_size()
    return (
        speaks_utf8()
        and "NO_COLOR" not in os.environ
        and os.environ.get("TERM", "dumb") not in ("dumb", "unknown", "")
        and size.columns >= COLUMNS
        and size.lines >= LINES
    )


def main() -> int:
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

    steps = step_titles(config, texts)
    with Keyboard() as keyboard:
        plain = Plain(keyboard, texts, steps, ascii_only=not speaks_utf8())
        ui = plain
        if not options.plain and fits_styled():
            wanted = config["sprites"]
            sprites = Sprites(wanted["frames"]) if wanted["enable"] else None
            ui = Styled(keyboard, texts, steps, config["title"], sprites)
        flow = Flow(config, texts, core, ui)
        code, problem = 0, None
        try:
            flow.run()
        except Problem as raised:
            code, problem = 1, raised
        except KeyboardInterrupt:
            code = 130
            flow.farewell = texts("interrupted")
        finally:
            core.stop_vault()
            ui.close()
        # Stays on the terminal, whatever the display did.
        if problem:
            plain.problem(str(problem), problem.advice, problem.detail)
        elif flow.farewell:
            plain.say(flow.farewell)
    return code


sys.exit(main())
