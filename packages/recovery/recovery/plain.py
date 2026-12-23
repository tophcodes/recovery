"""The display for every terminal: lines of text, one after the other."""

import shutil
import textwrap
from contextlib import contextmanager

from .keyboard import Keyboard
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
        steps: list[str],
        ascii_only: bool = False,
    ):
        self.steps = steps
        self.texts = texts
        self.keyboard = keyboard
        self.ascii_only = ascii_only

    def _paragraph(self, text: str) -> None:
        width = min(shutil.get_terminal_size().columns, 80) - 1
        self._write(textwrap.fill(text, max(width, 20), **WRAP))

    def _write(self, text: str, end: str = "\n") -> None:
        print(text.translate(ASCII) if self.ascii_only else text, end=end, flush=True)

    def close(self) -> None:
        pass

    def step(self, number: int) -> None:
        self._write(f"\n== {number}. {self.steps[number - 1]}")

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

    def secret(self, prompt: str) -> str:
        self._write(f"{prompt} ", end="")
        text = self.keyboard.line(lambda _: None)
        self._write("")
        return text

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
        while True:
            answer = self.ask(self.texts("number_prompt"))
            if answer.isdecimal() and 1 <= int(answer) <= len(options):
                return int(answer)
            self._write(self.texts("number_range", count=len(options)))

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
