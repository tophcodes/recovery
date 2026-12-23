"""The display for every terminal: lines of text, one after the other."""

import re
import shutil
import textwrap
from contextlib import contextmanager

from .keyboard import Keyboard
from .leaving import Leave
from .shares import HEX, Card
from .texts import Texts

ASCII = str.maketrans(
    {"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue", "ß": "ss"}
    | {"»": '"', "«": '"'}
)

# Addresses and paths stay in one piece.
WRAP = {"break_long_words": False, "break_on_hyphens": False}


class Plain:
    def __init__(
        self,
        keyboard: Keyboard,
        texts: Texts,
        ascii_only: bool = False,
    ):
        self.texts = texts
        self.keyboard = keyboard
        self.ascii_only = ascii_only
        # Whether the reader knows that typed shares stay visible.
        self.warned = False
        self.help_text = ""

    def _paragraph(self, text: str) -> None:
        width = min(shutil.get_terminal_size().columns, 80) - 1
        self._write(textwrap.fill(text, max(width, 20), **WRAP))

    def _write(self, text: str, end: str = "\n") -> None:
        print(text.translate(ASCII) if self.ascii_only else text, end=end, flush=True)

    def close(self) -> None:
        pass

    # --- the rooms

    def start(self, notes: list[str]) -> bool:
        texts = self.texts
        for text in (texts("start_text"), *notes, texts("start_read")):
            self.say(text)
        self.warn(texts("start_warning"))
        return self.confirm(texts("start_question"))

    def leave(self) -> bool:
        """The question at the start was enough."""
        return True

    def pick(self, scenarios: list[dict], chosen: int) -> int:
        self.help_text = ""
        self._write("")
        self.announce(self.texts("list_title"))
        for number, scenario in enumerate(scenarios, 1):
            self._write(f"{number}  {scenario['title']}")
            if scenario["text"]:
                self.say(scenario["text"])
        return self._number(len(scenarios), "plain_room") - 1

    def place(self, way: list[str], at: int, help_text: str) -> None:
        self.help_text = help_text or ""
        self._write(f"\n== {at + 1}/{len(way)} {way[at]}")

    def room(self, room: dict, exits: list[tuple], ticks: set) -> int:
        texts = self.texts
        if room["number"]:
            self._write(f"{room['id']}  {room['title']}")
        if room["text"]:
            self.say(room["text"])
        if room["warning"]:
            self.warn(room["warning"])
        if room["needs"]:
            self._write(texts("room_needs"))
        for need in room["needs"]:
            self.say(f"- {need}")
        for number, step in enumerate(room["steps"], 1):
            mark = "[x] " if number - 1 in ticks else ""
            self.say(f"{number}. {mark}{step['text']}")
            if step["command"]:
                for line in step["command"].strip().split("\n"):
                    self._write(f"   > {line}")
            if step["warning"]:
                self.warn(step["warning"])
            open_yet = room["checklist"] and number - 1 not in ticks
            if open_yet and self.confirm(texts("plain_ticked")):
                ticks.add(number - 1)
        if room["checklist"] and len(ticks) < len(room["steps"]):
            self._write(texts("room_open", count=len(room["steps"]) - len(ticks)))
        if room["helper"]:
            self.say(texts("room_helper", helper=room["helper"]))
        if room["end"] and len(exits) == 1:
            self._write(texts("room_ended"))
        self._write(f"\n{texts('room_exits')}")
        for number, (label, to) in enumerate(exits, 1):
            self._write(f"{number}  {label}{f' > {to}' if to else ''}")
        return self._number(len(exits), "plain_room") - 1

    def _number(self, count: int, prompt: str) -> int:
        """A number, or one of the letters that lead away."""
        texts = self.texts
        letters = {"back": texts("plain_back"), "leave": "q", "help": "?"}
        while True:
            answer = self.ask(texts(prompt, **letters)).lower()
            if answer.isdecimal() and 1 <= int(answer) <= count:
                return int(answer)
            if answer == letters["help"]:
                for text in (self.help_text, texts("help_general")):
                    if text:
                        self.say(text)
            elif answer in (letters["back"], letters["leave"]):
                raise Leave(quits=answer == letters["leave"])
            else:
                self._write(texts("number_range", count=count))

    def greet(self, text: str) -> None:
        """Only the styled display has room for small talk."""

    def say(self, *sentences: str) -> None:
        self._paragraph(" ".join(sentences))

    def announce(self, text: str) -> None:
        """What the reader has been waiting for."""
        self._paragraph(text)

    def show(self, output: str) -> None:
        """Output of another program, line by line."""
        self._write(output)

    def warn(self, text: str) -> None:
        self._paragraph(f"{self.texts('attention')}: {text}")

    def problem(self, message: str, advice: str, detail: str = "") -> None:
        self._write("")
        if detail:
            self._write(detail)
        self._paragraph(f"{self.texts('failed')}: {message}")
        self._paragraph(self.texts("what_now", advice=advice))

    def _show(self, prompt: str):
        shown = ""

        def changed(text: str) -> None:
            nonlocal shown
            if text.startswith(shown):
                self._write(text[len(shown) :], end="")
            else:
                self._write("\b \b" * (len(shown) - len(text)), end="")
            shown = text

        self._write(f"{prompt} ", end="")
        return changed

    def ask(self, prompt: str) -> str:
        # The rest of a pasted share must not show up in the answer.
        self.keyboard.forget()
        answer = self.keyboard.line(self._show(prompt), limit=20)
        self._write("")
        return answer.strip()

    def _type_line(self, prompt: str) -> str:
        """Visible input that keeps what was pasted along with it for later."""
        text = self.keyboard.line(self._show(prompt))
        self._write("")
        return text

    def _mark(self, card: Card, line: int) -> None:
        """Shows a line of the card, and points below it at what is wrong: a
        character, or check characters that do not match."""
        self._write(f"{line + 1:>3}  {card.row(line).rstrip()}")
        text = card.line(line)
        wrong = [at for at, c in enumerate(text) if c not in HEX][:1]
        if line in card.bad_lines():
            wrong = range(card.digits_in(line), len(text))
        if wrong:
            self._write(
                " " * (5 + card.column(line, wrong[0])) + "^" * len(wrong),
            )

    def _fill_line(self, card: Card, line: int) -> None:
        """Asks until the line has the right length and characters."""
        texts = self.texts
        prompt = texts("share_plain_line", line=line + 1, lines=card.lines)
        while True:
            text = re.sub(r"\s", "", self._type_line(prompt)).lower()
            if re.match(rf"({re.escape(card.label)}-)?\d{{1,2}}-", text):
                # The whole share, or its first line in another layout.
                card.paste(text)
                return
            text = text.replace("=", "")
            expected = card.expected_in(line)
            if len(text) != expected:
                self.say(
                    texts(
                        "share_plain_length",
                        line=line + 1,
                        count=len(text),
                        expected=expected,
                    )
                )
                continue
            card.replace(line, text)
            if all(character in HEX for character in text):
                return
            self._mark(card, line)
            place = next(at for at, c in enumerate(text) if c not in HEX) + 1
            self.say(texts("share_character", line=line + 1, place=place))

    def _fill_number(self, card: Card) -> None:
        texts = self.texts
        while True:
            prompt = texts("share_plain_number", label=card.label)
            text = re.sub(r"\s", "", self._type_line(prompt)).lower()
            text = text.removeprefix(f"{card.label}-")
            if re.match(r"\d{1,2}-.", text):
                card.paste(text)
                return
            text = text.rstrip("-")
            if text.isdecimal() and 1 <= int(text) <= card.total:
                if int(text) not in card.taken:
                    card.number = str(int(text))
                    return
                self.say(texts("share_twice", number=int(text)))
            else:
                self.say(texts("share_number_range"))

    def enter_card(self, card: Card, heading: str) -> None:
        texts = self.texts
        if not self.warned:
            self.warned = True
            self.warn(texts("share_watch"))
            self.say(texts("share_plain"))
        self._write(f"\n{heading}")
        if card.typed:
            for line in range(card.lines):
                self._mark(card, line)
        else:
            self.say(texts("share_howto_check" if card.checked else "share_howto"))
        restart = texts("share_restart")
        while True:
            if not card.number or int(card.number) in card.taken:
                self._fill_number(card)
            bad = card.bad_lines()
            if not bad and len(card.typed) < card.expected:
                line = len(card.typed) // card.width
                card.typed = card.typed[: line * card.width]
                self._fill_line(card, line)
                continue
            problem = card.problem()
            question = texts("share_plain_check", restart=restart)
            if bad:
                self._mark(card, bad[0])
                question = texts("share_plain_fix", line=bad[0] + 1, restart=restart)
            if problem:
                self.say(problem)
            typed = min(card.lines, -(-len(card.typed) // card.width))
            answer = self.ask(question).lower()
            if answer == restart:
                card.clear()
            elif answer == "0":
                self._fill_number(card)
            elif answer.isdecimal() and 1 <= int(answer) <= typed:
                self._fill_line(card, int(answer) - 1)
            elif not answer and bad:
                self._fill_line(card, bad[0])
            elif not answer and not problem:
                return

    def confirm(self, question: str) -> bool:
        texts = self.texts
        yes, no = texts("yes"), texts("no")
        while True:
            answer = self.ask(f"{question} [{yes}/{no}]").lower()
            if answer in (yes, texts("do_yes")):
                return True
            if answer in (no, texts("do_no")):
                return False
            self._write(texts("yes_or_no"))

    def pause(self, text: str = "") -> None:
        self.ask(f"{text} {self.texts('press_enter')}".strip())

    def choose(self, options: list[str]) -> int:
        self._write("")
        for number, option in enumerate(options, 1):
            self._write(f"{number}  {option}")
        return self._number(len(options), "plain_room")

    def clear(self) -> None:
        pass

    @contextmanager
    def busy(self, text: str, joke: str = ""):
        """Shows that work goes on. Yields the function that takes the progress."""
        self._write(f"{text} ...")
        tenth = 0

        def progress(done: float) -> None:
            nonlocal tenth
            if int(done * 10) > tenth:
                tenth = int(done * 10)
                self._write(f"  {tenth * 10} %")

        yield progress
