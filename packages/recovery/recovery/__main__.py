import argparse
import json
import os
import signal
import sys
from pathlib import Path

from .core import Problem, Recovery, default_directory
from .flow import STEPS, Flow
from .keyboard import Keyboard
from .plain import Plain
from .styled import COLUMNS, LINES, Styled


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
    parser = argparse.ArgumentParser(prog="recovery")
    parser.add_argument("--config", type=Path, required=True, help=argparse.SUPPRESS)
    parser.add_argument("--access", type=Path, required=True, help=argparse.SUPPRESS)
    parser.add_argument("--web-vault", type=Path, required=True, help=argparse.SUPPRESS)
    parser.add_argument(
        "--directory", type=Path, default=default_directory(), help="Arbeitsordner"
    )
    parser.add_argument(
        "--plain", action="store_true", help="schlichte Anzeige, Zeile für Zeile"
    )
    options = parser.parse_args()
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        print("Bitte starte das Programm direkt in einem Terminal.", file=sys.stderr)
        return 2

    sys.stdout.reconfigure(encoding="utf-8")
    core = Recovery(
        json.loads(options.config.read_text()),
        options.access,
        options.web_vault,
        options.directory,
    )

    # A closed window must not leave the vault running.
    def leave(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGHUP, leave)
    signal.signal(signal.SIGTERM, leave)

    with Keyboard() as keyboard:
        plain = Plain(keyboard, STEPS, ascii_only=not speaks_utf8())
        ui = plain if options.plain or not fits_styled() else Styled(keyboard, STEPS)
        flow = Flow(core, ui)
        code, problem = 0, None
        try:
            flow.run()
        except Problem as raised:
            code, problem = 1, raised
        except KeyboardInterrupt:
            code = 130
            flow.farewell = "Abgebrochen. Beim nächsten Start geht es hier weiter."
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
