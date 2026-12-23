"""The display for a terminal of at least 80 by 24: title and clock on top, tiles
in the middle, the keys below.

It draws on the terminal's second screen, which keeps no scrollback, and wipes
it before leaving. That is where the reader types the shares.
"""

import os
import shutil
import signal
import sys
import threading
import time
from contextlib import contextmanager, suppress

from .keyboard import Keyboard, Paste
from .leaving import Leave, WantsPlain
from .page import BOLD, HEIGHT, PLAIN, REVERSE, WIDTH, WRONG, Page, wrap
from .shares import HEX, Card
from .soot import Sprites
from .texts import Texts

COLUMNS, LINES = 80, 24
# The tile for shares and progress: 54 characters of text and its border.
MAIN = 58
SPEECH = 40  # characters a second
LABEL = 15

# The swarm on the start screen.
SWARM = (
    ("a4", {"pose": "wave", "expression": "joy"}),
    ("b1", {"pose": "rest", "expression": "curious"}),
    ("c9", {"pose": "cheer", "expression": "wide"}),
)
LEAVING = (("b1", {"pose": "wave", "expression": "calm"}),)
CARRYING = {"pose": "carry", "expression": "joy"}
WAVING = {"pose": "wave", "expression": "wide"}


def short(text: str, width: int) -> str:
    return text if len(text) <= width else text[: max(width - 1, 0)] + "…"


class Styled:
    # A word beside the title, for builds that are special.
    mark = ""

    def __init__(
        self,
        keyboard: Keyboard,
        texts: Texts,
        title: str,
        sprites: Sprites | None,
        motion: bool = True,
    ):
        self.texts = texts
        self.title = title
        self.sprites = sprites
        self.keyboard = keyboard
        self.motion = motion
        self.began = time.monotonic()
        # Where the reader is: titles of the rooms on the way, and the place.
        self.way, self.at, self.help_text = [], None, ""
        self.blocks = []  # (texts, style) or (texts, style, heading)
        self.greeting = ""
        self.look, self.seed = WAVING, "guide"
        self.busy_text = ""
        self.prompt = []
        self.keys = []
        self.speech, self.speech_began = "", 0.0
        # Set while drawing: whether something moves or is still being said.
        self.moves = self.speaking = False
        self.view = self._run_view
        self.drawn, self.too_small = [], False
        self.lock = threading.Lock()
        # The card being typed, the first of its lines in view, and where the
        # cursor stands: line of the text area and column.
        self.card, self.heading, self.first = None, "", 0
        self.hidden = False
        self.cursor = 0, 0
        self.before = signal.signal(signal.SIGWINCH, lambda *_: keyboard.wake())
        # Second screen, no cursor, pasted text comes marked as such.
        sys.stdout.write("\x1b[?1049h\x1b[?25l\x1b[?2004h\x1b[2J")

    def close(self) -> None:
        signal.signal(signal.SIGWINCH, self.before)
        # A closed window takes its second screen along.
        with suppress(OSError):
            sys.stdout.write(
                "\x1b[0m\x1b[?2004l\x1b[2J\x1b[H\x1b[?25h\x1b[?1049l",
            )
            sys.stdout.flush()

    # --- drawing

    @property
    def frame(self) -> int:
        """Four a second, or -1 when nothing may move."""
        if not self.motion:
            return -1
        return int((time.monotonic() - self.began) * 4)

    def _draw(self) -> None:
        with self.lock:
            self._draw_page()

    def _draw_page(self) -> None:
        size = shutil.get_terminal_size()
        self.moves = self.speaking = False
        self.too_small = size.columns < COLUMNS or size.lines < LINES
        page = Page(size.columns, size.lines)
        cursor = "\x1b[?25l"
        if self.too_small:
            self._draw_too_small(page)
        else:
            self._draw_head(page)
            self.view(page)
            self._draw_keys(page)
            if self.card and self.view == self._run_view:
                y, x = self.cursor
                cursor = f"\x1b[{self.text_y + y + 1};{self.text_x + x + 1}H\x1b[?25h"
        rows = page.rows()
        if len(rows) != len(self.drawn) or size.columns != self.width:
            self.drawn = [None] * len(rows)
        self.width = size.columns
        changed = [
            f"\x1b[{y + 1};1H{row}"
            for y, row in enumerate(rows)
            if row != self.drawn[y]
        ]
        self.drawn = rows
        sys.stdout.write("\x1b[?25l" + "".join(changed) + cursor)
        sys.stdout.flush()

    width = 0

    def _draw_too_small(self, page: Page) -> None:
        texts = self.texts
        lines = wrap(
            texts(
                "small_window",
                columns=page.columns,
                lines=page.lines,
                needed=f"{COLUMNS} x {LINES}",
            ),
            page.columns - 2,
        )
        styled = [(line, BOLD) for line in lines]
        styled += [
            (line, PLAIN) for line in wrap(texts("small_help"), page.columns - 2)
        ]
        styled.append((f"P  {texts('small_plain')}", PLAIN))
        for y, (line, style) in enumerate(
            styled, max(0, (page.lines - len(styled)) // 2)
        ):
            page.put(1, y, line, style)

    def _draw_head(self, page: Page) -> None:
        now = time.localtime()
        zone = time.strftime("%z", now)
        clock = time.strftime("%H:%M:%S" if self.motion else "%H:%M", now)
        page.put(1, 0, short(self.title, 50), BOLD)
        if self.mark:
            page.put(len(short(self.title, 50)) + 3, 0, f" {self.mark} ", REVERSE)
        page.put(page.columns - len(clock) - 1, 0, clock, BOLD)
        zone = f"UTC{zone[:3]}:{zone[3:]}"
        page.put(page.columns - len(zone) - 1, 1, zone)
        if self.at is not None and self.view in (self._room_view, self._run_view):
            self._draw_progress(page, page.columns - len(zone) - 4)

    def _draw_progress(self, page: Page, room: int) -> None:
        """Like the conductor on the printed cards: done, here, still to come."""
        count = len(self.way)
        title = f" {self.at + 1}/{count} {short(self.way[self.at], LABEL)}"
        pitch = max(1, min(4, (room - len(title)) // count))
        x = 1
        for number in range(count):
            here = number == self.at
            page.put(x, 1, "■" if number < self.at else "▣" if here else "□", BOLD)
            if number < count - 1:
                line = "━" if number < self.at else "─"
                page.put(x + 1, 1, line * (pitch - 1))
            x += pitch
        page.put(x - pitch + 1, 1, title, BOLD)

    def _draw_keys(self, page: Page) -> None:
        x, y = 1, page.lines - 1
        for key, meaning in self.keys:
            if x + len(key) + len(meaning) + 3 > page.columns:
                break
            page.put(x, y, f" {key} ", REVERSE)
            page.put(x + len(key) + 3, y, meaning)
            x += len(key) + len(meaning) + 5

    def _area(self, page: Page) -> tuple[int, int, int, int]:
        """Where the tiles lie: x, y, width, height. More room, more air."""
        air = 1 if page.lines >= 32 else 0
        side = 1 if page.columns >= 110 else 0
        return side, 2 + air, page.columns - 2 * side, page.lines - 3 - 2 * air

    def _gaps(self, page: Page) -> tuple[int, int]:
        return 2 if page.columns >= 110 else 1, 1 if page.lines >= 32 else 0

    def _say(self, text: str) -> tuple[str, int]:
        """What is said and how much of it so far."""
        if text != self.speech:
            self.speech, self.speech_began = text, time.monotonic()
        said = int((time.monotonic() - self.speech_began) * SPEECH) + 1
        if not self.motion or said >= len(text):
            return text, len(text)
        self.speaking = True
        return text, said

    def _speech(self, page: Page, x: int, y: int, width: int, text: str) -> int:
        """Types a sentence out. Returns the lines it takes in the end."""
        full, left = self._say(self.texts("quote", text=text))
        lines = wrap(full, width)
        for row, line in enumerate(lines):
            page.put(x, y + row, line[: max(left, 0)], BOLD)
            left -= len(line) + 1
        return len(lines)

    def _stage(self, page: Page, x, y, width, height, look, seed) -> None:
        self.moves = self.motion
        page.stage(x, y, width, height, self.sprites, look, seed, self.frame)

    def _talk(self, page: Page, x, y, width, height, text, look, seed) -> None:
        """A tile with a sprite in the light and what it says below."""
        page.tile(x, y, width, height)
        lines = len(wrap(self.texts("quote", text=text), width - 4))
        light = max(height - 2 - lines, HEIGHT)
        self._stage(page, x + 1, y + 1, width - 2, light, look, seed)
        self._speech(page, x + 2, y + 1 + light, width - 4, text)

    def _way_tile(self, page: Page, x, y, width, height) -> None:
        """The rooms on the way below each other."""
        page.tile(x, y, width, height)
        if self.at is None:
            return
        room = height - 2
        count = len(self.way)
        pitch = 2 if count * 2 - 1 <= room else 1
        first = max(0, min(self.at - room // 2, count - room)) if pitch == 1 else 0
        for number in range(first, count):
            at = y + 1 + (number - first) * pitch
            if at > y + room:
                break
            title = short(self.way[number], width - 6)
            here = number == self.at
            mark = "■" if number < self.at else "▣" if here else "□"
            page.put(x + 2, at, mark, BOLD if here else PLAIN)
            page.put(x + 4, at, title, BOLD if here else PLAIN)
            if pitch == 2 and number < count - 1:
                page.put(x + 2, at + 1, "┃" if number < self.at else "│")

    def _put_lines(self, page: Page, x: int, y: int, lines: list) -> None:
        """Lines of text with a style, or lines made of such pieces."""
        for row, (line, style) in enumerate(lines, y):
            at = x
            for text, look in line if isinstance(line, list) else [(line, style)]:
                page.put(at, row, text, look)
                at += len(text)

    def _warning(self, text: str, width: int, heading: str = "attention") -> list:
        head = f"▞▞▞ {self.texts(heading)} "
        lines = [(head + "▞" * (width - len(head)), BOLD)]
        return lines + [(line, BOLD) for line in wrap(text, width)]

    # --- keys

    def _pace(self) -> float:
        """How long nothing on the page will change."""
        if self.speaking:
            return 0.05
        if self.moves:
            return 0.25
        now = time.time()
        return 1 - now % 1 if self.motion else 60 - now % 60

    def _key(self, typing: bool = False) -> str | None:
        """Draws and waits. None means that only time went by.

        `typing` leaves the letters alone that mean something elsewhere.
        """
        self._draw()
        key = self.keyboard.key(self._pace())
        if key is None:
            return None
        if self.too_small:
            if key in ("p", "P"):
                raise WantsPlain
            return None
        if key == "?" and self.view != self._dialog_view:
            self._help()
            return None
        if not typing and key in ("m", "M"):
            self.motion = not self.motion
            return None
        if not typing and key in ("q", "Q"):
            raise Leave(quits=True)
        if key == "escape":
            raise Leave
        return key

    def _hints(self, *names: str) -> list:
        """Keys and their meaning. Whoever has less room sees the first ones."""
        texts = self.texts
        keys = {"choose": "↑↓", "sides": "←→", "tick": texts("key_space")}
        keys |= {"back": "Esc", "help": "?", "leave": "Q", "hide": "Tab"}
        keys |= {"show": "Tab", "clear": texts("key_clear")}
        return [(keys.get(name, "Enter"), texts(f"do_{name}")) for name in names]

    # --- start screen, questions and help

    def _dialog(
        self, content: list, buttons: list[str], swarm=(), escape="back"
    ) -> int:
        """A window in the middle with buttons. Returns the one chosen."""
        before = self.view, self.keys, self.blocks
        self.dialog = content, buttons, swarm
        self.button = 0
        self.view = self._dialog_view
        self.keys = self._hints(*(["sides"] if len(buttons) > 1 else []), "confirm")
        self.keys.append(("Esc", self.texts(f"do_{escape}")))
        self.keyboard.forget()
        try:
            while True:
                key = self._key()
                if key == "enter":
                    return self.button
                if key in ("left", "up", "right", "down", "\t"):
                    step = -1 if key in ("left", "up") else 1
                    self.button = (self.button + step) % len(buttons)
                for number, button in enumerate(buttons):
                    # The first letter of a button does the same.
                    if key and key.lower() == button[0].lower():
                        return number
        finally:
            self.view, self.keys, self.blocks = before

    def _dialog_view(self, page: Page) -> None:
        content, buttons, swarm = self.dialog
        x, y, width, height = self._area(page)
        wide = min(66, width)
        lines = []
        for kind, text in content:
            if kind == "title":
                lines += [(text, BOLD), ("", PLAIN)]
            elif kind == "warning":
                inner = wide - 8
                lines.append((f"┌{'─' * (inner + 2)}┐", BOLD))
                lines += [(f"│ {t.ljust(inner)} │", BOLD) for t in wrap(text, inner)]
                lines.append((f"└{'─' * (inner + 2)}┘", BOLD))
            else:
                lines += [(line, PLAIN) for line in wrap(text, wide - 4)]
        # Air around the buttons, unless it would take the room of the sprites.
        roomy = height >= len(lines) + 5 + (HEIGHT if swarm else 0)
        if roomy:
            lines.append(("", PLAIN))
        tall = len(lines) + 3 + (1 if roomy else 0)
        sprites = min(12, max(0, height - tall)) if self.sprites and swarm else 0
        if sprites < HEIGHT:
            sprites = 0
        top = y + max(0, (height - tall - sprites) // 2)
        left = x + (width - wide) // 2
        if sprites:
            tall_light = min(sprites * 2, sprites + tall)
            page.light(left - 5, top - 1, wide + 10, tall_light, core=0.8, fade=9)
            size = round(sprites * WIDTH / HEIGHT)
            step = wide // len(swarm)
            self.moves = self.motion
            for number, (seed, look) in enumerate(swarm):
                picture = self.sprites.picture(look, seed, size, sprites, self.frame)
                at = left + step * number + (step - max(map(len, picture))) // 2
                page.sprite(at, top + sprites - len(picture) + 1, picture)
        top += sprites
        page.tile(left, top, wide, tall, live=True)
        self._put_lines(page, left + 2, top + 1, lines[: height - 3])
        at = left + 2
        for number, button in enumerate(buttons):
            on = number == self.button
            page.put(
                at,
                top + tall - 2 - roomy,
                f"   {button}   " if on else f"[  {button}  ]",
                REVERSE + BOLD if on else PLAIN,
            )
            at += len(button) + 9

    def start(self, notes: list[str]) -> bool:
        """The first page. Whether the reader wants to begin."""
        texts = self.texts
        content = [("title", texts("start_title")), ("text", texts("start_text"))]
        content += [("text", note) for note in notes]
        content += [("text", texts("start_read")), ("warning", texts("start_warning"))]
        content.append(("text", texts("start_question")))
        buttons = [texts("do_yes").capitalize(), texts("do_no").capitalize()]
        try:
            return self._dialog(content, buttons, SWARM, "leave") == 0
        except Leave:
            return False

    def leave(self) -> bool:
        """Whether the reader quits after all. Nothing has been changed yet."""
        texts = self.texts
        content = [("title", texts("leave_title")), ("text", texts("leave_text"))]
        buttons = [texts("do_back").capitalize(), texts("failed_leave")]
        try:
            return self._dialog(content, buttons, LEAVING) == 1
        except Leave as leave:
            return leave.quits

    def _help(self) -> None:
        texts = self.texts
        content = [("title", texts("help_title"))]
        for text in (self.help_text, texts("help_keys"), texts("help_general")):
            if text:
                content += [("text", text), ("text", "")]
        with suppress(Leave):
            self._dialog(content, [texts("do_back").capitalize()])

    # --- the list of scenarios

    def pick(self, scenarios: list[dict], chosen: int) -> int:
        self.scenarios, self.chosen = scenarios, chosen
        self.view, self.help_text = self._list_view, ""
        self.keys = self._hints("choose", "open", "back", "help", "leave")
        self.keyboard.forget()
        while True:
            key = self._key()
            if key == "enter":
                return self.chosen
            if key in ("up", "down"):
                step = 1 if key == "down" else -1
                self.chosen = (self.chosen + step) % len(scenarios)
            elif key and key.isdecimal() and 1 <= int(key) <= len(scenarios):
                self.chosen = int(key) - 1

    def _list_view(self, page: Page) -> None:
        x, y, width, height = self._area(page)
        gap, air = self._gaps(page)
        left = (width - gap) * 47 // 100
        # Every scenario is a tile, with a small sprite when there is room.
        count = len(self.scenarios)
        tall = min(HEIGHT + 2, (height + air) // count - air)
        if tall < HEIGHT + 2:
            tall = 3
        fits = max(1, (height + air) // (tall + air))
        first = max(0, min(self.chosen - fits // 2, count - fits))
        for row, scenario in enumerate(self.scenarios[first : first + fits]):
            at = y + row * (tall + air)
            on = first + row == self.chosen
            page.tile(x, at, left, tall, live=on)
            lamp = 0
            if tall > 3 and self.sprites and left > WIDTH + 24:
                lamp = WIDTH + 2
                self._stage(
                    page,
                    x + 1,
                    at + 1,
                    lamp,
                    tall - 2,
                    scenario["sprite"],
                    scenario["id"],
                )
            inner = left - 2 - lamp
            title = f" {short(scenario['title'], inner - 2)}".ljust(inner)
            for line in range(1, tall - 1):
                text = title if line == tall // 2 else " " * inner
                page.put(x + 1 + lamp, at + line, text, REVERSE + BOLD if on else PLAIN)
        # Beside it a stage for the chosen one.
        scenario = self.scenarios[self.chosen]
        right, wide = x + left + gap, width - left - gap
        page.tile(right, y, wide, height, live=True)
        lines = [(scenario["title"], BOLD)]
        lines += [(line, PLAIN) for line in wrap(scenario["text"], wide - 4)]
        said = 0
        if scenario["greeting"]:
            said = len(wrap(self.texts("quote", text=scenario["greeting"]), wide - 4))
        light = height - 2 - len(lines) - said - (2 if height > 30 else 1)
        if self.sprites and light >= HEIGHT:
            self._stage(
                page,
                right + 1,
                y + 1,
                wide - 2,
                light,
                scenario["sprite"],
                scenario["id"],
            )
        else:
            light = 0
        top = y + 1 + light
        self._put_lines(page, right + 2, top, lines)
        if said:
            top += len(lines) + (1 if height > 30 else 0)
            self._speech(page, right + 2, top, wide - 4, scenario["greeting"])

    # --- rooms

    def place(self, way: list[str], at: int, help_text: str) -> None:
        """Says where the reader is now."""
        if self.view != self._run_view:
            self.blocks = []
        self.view = self._run_view
        self.way, self.at, self.help_text = way, at, help_text or ""
        self.greeting = ""
        self.keys = self._hints("back", "help")

    def room(self, room: dict, exits: list[tuple], ticks: set) -> int:
        """Shows a room. Returns the number of the exit the reader takes."""
        self.here, self.exits, self.ticks = room, exits, ticks
        self.items = list(range(len(room["steps"]))) if room["checklist"] else []
        # The first thing to do, or else the first way out.
        left = [step for step in self.items if step not in ticks]
        self.focus = left[0] if left else len(self.items)
        self.offset, self.follow = 0, True
        self.view = self._room_view
        self.keyboard.forget()
        while True:
            on_step = self.focus < len(self.items)
            hints = ["choose", "tick" if on_step else "go", "back", "help", "leave"]
            self.keys = self._hints(*hints)
            key = self._key()
            if key in ("enter", " ") and self.speaking:
                # The first press only ends the speech.
                self.speech_began = 0
            elif key in ("enter", " ") and on_step:
                ticks ^= {self.focus}
                if self.focus in ticks:
                    self.focus += 1
                self.follow = True
            elif key == "enter":
                return self.focus - len(self.items)
            elif key in ("up", "down", "\t"):
                step = -1 if key == "up" else 1
                self.focus = (self.focus + step) % (len(self.items) + len(exits))
                self.follow = True
            elif key in ("page up", "page down"):
                self.offset += (1 if key == "page down" else -1) * self.page_size
                self.follow = False
            elif key and key.isdecimal() and 1 <= int(key) <= len(exits):
                self.focus = len(self.items) + int(key) - 1

    def _room_lines(self, width: int, with_needs: bool) -> tuple[list, dict]:
        """The text of a room, and in which line each step begins."""
        room, texts = self.here, self.texts
        title = [(room["title"], BOLD)]
        if room["number"]:
            title = [(f" {room['id']} ", REVERSE), (" ", PLAIN), *title]
        lines, places = [(title, PLAIN), ("", PLAIN)], {}
        if room["text"]:
            for part in room["text"].split("\n"):
                lines += [(line, PLAIN) for line in wrap(part, width)]
            lines.append(("", PLAIN))
        if room["warning"]:
            lines += [*self._warning(room["warning"], width), ("", PLAIN)]
        if with_needs:
            lines.append((texts("room_needs"), BOLD))
            for need in room["needs"]:
                for row, line in enumerate(wrap(need, width - 2)):
                    lines.append((("  " if row else "- ") + line, PLAIN))
            lines.append(("", PLAIN))
        for number, step in enumerate(room["steps"]):
            places[number] = len(lines)
            mark = f"{number + 1}".ljust(3)
            if room["checklist"]:
                mark = "[x] " if number in self.ticks else "[ ] "
            on = room["checklist"] and self.focus == number
            for row, line in enumerate(wrap(step["text"], width - len(mark))):
                head = (mark if row == 0 else " " * len(mark), BOLD)
                look = REVERSE + BOLD if on else PLAIN
                lines.append(([head, (line, look)], PLAIN))
            indent = " " * len(mark)
            if step["command"]:
                room_for = width - len(mark) - 2
                for command in step["command"].strip().split("\n"):
                    for at in range(0, len(command), room_for):
                        head = "> " if at == 0 else "  "
                        part = command[at : at + room_for]
                        lines.append((indent + head + part, BOLD))
            if step["warning"]:
                warning = self._warning(step["warning"], width - len(mark))
                lines += [(indent + line, style) for line, style in warning]
            if not room["checklist"]:
                lines.append(("", PLAIN))
        if room["helper"]:
            if room["checklist"]:
                lines.append(("", PLAIN))
            helper = texts("room_helper", helper=room["helper"])
            lines += [(line, PLAIN) for line in wrap(helper, width)]
        if room["end"] and len(self.exits) == 1:
            lines.append((texts("room_ended"), PLAIN))
        while lines and lines[-1][0] == "":
            lines.pop()
        return lines, places

    def _room_view(self, page: Page) -> None:
        room, texts = self.here, self.texts
        x, y, width, height = self._area(page)
        gap, air = self._gaps(page)
        # The exits lie below everything.
        low = len(self.exits) + 2
        top = height - low - air
        side = min(max(21, width * 38 // 100), 60) if width >= 100 else 21
        main = width - side - gap
        right = x + main + gap
        warned = room["warning"] or any(step["warning"] for step in room["steps"])
        talks = bool(room["greeting"] and self.sprites and not warned)
        bag = []
        for need in room["needs"]:
            for row, line in enumerate(wrap(need, side - 6)):
                bag.append(("  " if row else "- ") + line)
        bag_tall = len(bag) + 3
        said = len(wrap(texts("quote", text=room["greeting"] or ""), side - 4))
        needed = HEIGHT + 2 + said if talks else 5
        if talks and needed > top:
            talks, needed = False, 5
        beside = bool(bag) and needed + air + bag_tall <= top
        lines, places = self._room_lines(main - 4, bool(bag) and not beside)
        self.page_size = top - 2
        last = max(0, len(lines) - self.page_size)
        if self.follow and self.focus in places:
            at = places[self.focus]
            self.offset = min(self.offset, at)
            self.offset = max(self.offset, at + 3 - self.page_size)
        self.offset = max(0, min(self.offset, last))
        page.tile(x, y, main, top, live=True, more=self.offset < last)
        self._put_lines(
            page, x + 2, y + 1, lines[self.offset : self.offset + self.page_size]
        )
        rest = top - (bag_tall + air if beside else 0)
        if talks:
            self._talk(
                page, right, y, side, rest, room["greeting"], room["sprite"], room["id"]
            )
        else:
            self._way_tile(page, right, y, side, rest)
        if beside:
            page.tile(right, y + rest + air, side, bag_tall)
            page.put(right + 2, y + rest + air + 1, texts("room_needs"), BOLD)
            for row, line in enumerate(bag, y + rest + air + 2):
                page.put(right + 2, row, line)
        title = texts("room_exits")
        left = len(self.items) - len(self.ticks)
        if left:
            title += "  " + texts("room_open", count=left)
        page.tile(x, y + height - low, width, low, title=title)
        for number, (label, to) in enumerate(self.exits):
            on = self.focus - len(self.items) == number
            text = f" {'▶' if on else ' '} {label}{f' → {to}' if to else ''}"
            page.put(
                x + 1,
                y + height - low + 1 + number,
                short(text, width - 2).ljust(width - 2),
                REVERSE + BOLD if on else PLAIN,
            )

    # --- a room in which the program works or asks

    def _run_view(self, page: Page) -> None:
        x, y, width, height = self._area(page)
        gap, _ = self._gaps(page)
        main = MAIN if width < 100 else max(MAIN, (width - gap) * 62 // 100)
        room, text_width = height - 2, min(main - 4, 76)
        if self.card:
            lines = self._card_lines(min(text_width, 60), room)
        else:
            lines = self._block_lines(text_width)
        page.tile(x, y, main, height, live=True)
        self.text_x, self.text_y = x + 2, y + 1
        # The newest lines matter most.
        self._put_lines(page, x + 2, y + 1, lines[-room:])
        right, side = x + main + gap, width - main - gap
        if self.greeting and self.sprites and not self.card:
            look = CARRYING if self.busy_text else self.look
            self._talk(page, right, y, side, height, self.greeting, look, self.seed)
        elif self.busy_text and self.sprites:
            page.tile(right, y, side, height)
            self._stage(
                page, right + 1, y + 1, side - 2, height - 2, CARRYING, self.seed
            )
        else:
            self._way_tile(page, right, y, side, height)

    def _block_lines(self, width: int) -> list:
        lines = []
        for texts, style, *heading in self.blocks:
            for text in heading:
                head = f"▞▞▞ {text} "
                lines.append((head + "▞" * (width - len(head)), BOLD))
            for text in texts:
                lines += [(line, style) for line in wrap(text, width)]
            lines.append(("", PLAIN))
        for text, style, *indent in self.prompt:
            lines += [(line, style) for line in wrap(text, width, *indent)]
        return lines

    def clear(self) -> None:
        self.blocks = []
        self.greeting = ""

    def greet(self, text: str) -> None:
        self.greeting = text

    def _add(self, *block) -> None:
        self.blocks.append(block)
        self._draw()

    def say(self, *sentences: str) -> None:
        self._add([" ".join(sentences)], PLAIN)

    def announce(self, text: str) -> None:
        self._add([text], BOLD)

    def show(self, output: str) -> None:
        self._add(output.splitlines(), PLAIN)

    def warn(self, text: str) -> None:
        self.greeting = ""
        self._add([text], BOLD, self.texts("attention"))

    def problem(self, message: str, advice: str, detail: str = "") -> None:
        self.clear()
        self.blocks.append(([message], BOLD, self.texts("failed")))
        if detail:
            self.blocks.append((detail.splitlines(), PLAIN))
        self._add([self.texts("what_now", advice=advice)], PLAIN)

    def ask(self, prompt: str) -> str:
        """A short line of text."""
        self.keyboard.forget()
        self.keys = self._hints("continue", "back", "help")
        text = ""
        try:
            while True:
                self.prompt = [(prompt, BOLD), (f"▶ {text}█", PLAIN)]
                key = self._key(typing=True)
                if key == "enter":
                    return text.strip()
                if key == "backspace":
                    text = text[:-1]
                elif key and len(key) == 1 and key.isprintable():
                    text = (text + key)[:20]
        finally:
            self.prompt = []

    def enter_card(self, card: Card, heading: str) -> None:
        """A box like the printed card, to type into and to correct."""
        self.clear()
        self.card, self.heading = card, heading
        try:
            while True:
                hide = "show" if self.hidden else "hide"
                self.keys = self._hints("done", hide, "clear", "back", "help")
                key = self._key(typing=True)
                if key is None:
                    continue
                if key == "enter":
                    if not card.problem():
                        return
                elif key == "\t":
                    self.hidden = not self.hidden
                elif key == "\x15":
                    card.clear()
                elif isinstance(key, Paste):
                    card.paste(key)
                elif len(key) > 1:
                    card.press(key)
                elif key.isprintable():
                    card.type(key)
        finally:
            self.card = None
            self.keys = self._hints("back", "help")

    def _card_lines(self, width: int, room: int) -> list:
        """The page around the box. Also finds the place of the cursor."""
        card, texts = self.card, self.texts
        above = [(self.heading, BOLD)]
        ending = "_check" if card.checked else ""
        above += self._wrapped(texts("share_watch"), width, PLAIN)
        above += self._wrapped(texts("share_howto" + ending), width, PLAIN)
        if card.taken:
            numbers = ", ".join(map(str, sorted(card.taken)))
            above += self._wrapped(
                texts("share_numbers", numbers=numbers), width, PLAIN
            )
        status = card.problem() or texts("share_full" + ending)
        below = self._wrapped(status, width, BOLD)
        # Besides the digits: the box with the number, the status, an empty line.
        visible = min(card.shown_lines, room - len(above) - 3 - 2 - 1)
        line, place = card.cursor
        self.first = min(self.first, max(line, 0))
        self.first = max(self.first, line - visible + 1)
        self.first = max(0, min(self.first, card.shown_lines - visible))
        label = f"{card.label}-"
        # Room for the digits, or for the label and the number above them.
        inner = max(card.columns, len(label) + 3)

        def row(mark: str, cells: list, count: str = "") -> tuple:
            end = " " * (inner + 3 - len(cells)) + f"{count:>6}│"
            return [(f"│ {mark} ", PLAIN), *cells, (end, PLAIN)], PLAIN

        edge = "─" * (inner + 14)
        lines = [*above, (f"╭{edge}╮", PLAIN)]
        here = "▶" if line == -1 else " "
        number = "•" * len(card.number) if self.hidden else card.number
        cells = [(c, PLAIN) for c in label] + [(c, BOLD) for c in number]
        lines.append(row(f"{here}  ", [*cells, ("-", PLAIN)]))
        if line == -1:
            self.cursor = len(lines) - 1, 6 + len(label) + place
        bad_lines = card.bad_lines()
        for at in range(self.first, self.first + visible):
            text, expected = card.line(at), card.expected_in(at)
            cells = [(character, PLAIN) for character in card.row(at)]
            wrong = at in bad_lines
            for index, character in enumerate(text):
                strange = character not in HEX or index >= expected
                wrong = wrong or strange
                # In a line that does not match, its check characters stand out.
                strange = strange or (at in bad_lines and index >= card.digits_in(at))
                style = WRONG if strange else BOLD if at == line else PLAIN
                shown = "•" if self.hidden and character in HEX else character
                cells[card.column(at, index)] = shown, style
            mark = "▶" if at == line else " "
            count = f"{len(text)}/{expected}{'!' if wrong else ' '}"
            lines.append(row(f"{mark}{at + 1:>2}", cells, count))
            if at == line:
                self.cursor = len(lines) - 1, 6 + card.column(at, place)
        if self.first + visible < card.shown_lines:
            edge = edge[:-4] + " … ─"
        lines.append((f"╰{edge}╯", PLAIN))
        return lines + below

    def _wrapped(self, text: str, width: int, style: str) -> list:
        """At most two lines, so that the box keeps its room."""
        lines = wrap(text, width)
        if len(lines) > 2:
            lines = [lines[0], short(" ".join(lines[1:]), width)]
        return [(line, style) for line in lines]

    def _choice(self, allowed: list[str], prompt: list, keys: list) -> str:
        self.keyboard.forget()
        self.prompt = prompt
        self.keys = [*keys, *self._hints("back", "help", "leave")]
        try:
            while (key := self._key()) not in allowed:
                pass
        finally:
            self.prompt, self.keys = [], self._hints("back", "help")
        return key

    def confirm(self, question: str) -> bool:
        texts = self.texts
        yes, no = texts("yes"), texts("no")
        keys = [(yes.upper(), texts("do_yes")), (no.upper(), texts("do_no"))]
        allowed = [yes, no, yes.upper(), no.upper()]
        return self._choice(allowed, [(question, BOLD)], keys).lower() == yes

    def pause(self, text: str = "") -> None:
        self._choice(["enter"], [(text, BOLD)], self._hints("continue"))
        self.clear()

    def choose(self, options: list[str]) -> int:
        """A menu: arrows and Enter, or the number."""
        self.keyboard.forget()
        chosen = 0
        self.keys = [(f"1-{len(options)}", self.texts("do_choose"))]
        self.keys += self._hints("open", "back", "help", "leave")
        try:
            while True:
                self.prompt = [
                    (
                        f"{'▶' if n == chosen else ' '} {n + 1}  {text}",
                        BOLD if n == chosen else PLAIN,
                        5,
                    )
                    for n, text in enumerate(options)
                ]
                key = self._key()
                if key == "enter":
                    return chosen + 1
                if key in ("up", "down"):
                    chosen = (chosen + (1 if key == "down" else -1)) % len(options)
                elif key and key.isdecimal() and 1 <= int(key) <= len(options):
                    return int(key)
        finally:
            self.prompt, self.keys = [], self._hints("back", "help")

    @contextmanager
    def busy(self, text: str, joke: str = ""):
        """A sprite carries things while the work goes on."""
        done, share, plain = threading.Event(), 0.0, False
        self.greeting, self.busy_text = joke, text
        self.keys = []

        def progress(value: float) -> None:
            nonlocal share
            share = value

        def animate() -> None:
            nonlocal plain
            while not done.is_set():
                bar = "█" * int(share * 30)
                dots = "." * (max(self.frame, 0) % 4)
                self.prompt = [
                    (f"{text} {dots}", BOLD),
                    (f"{bar:░<30} {int(share * 100)} %" if share else "", PLAIN),
                ]
                try:
                    self._key(typing=True)
                except WantsPlain:
                    plain = True
                except Leave:
                    # Nothing can be left in the middle of the work.
                    pass
                except KeyboardInterrupt:
                    os.kill(os.getpid(), signal.SIGINT)

        worker = threading.Thread(target=animate)
        worker.start()
        try:
            yield progress
        finally:
            done.set()
            self.keyboard.wake()
            worker.join()
            self.prompt, self.greeting, self.busy_text = [], "", ""
            self.keys = self._hints("back", "help")
        if plain:
            raise WantsPlain
