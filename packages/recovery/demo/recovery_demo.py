"""The recovery program with cards to choose from, for the test data.

Nothing in the program itself knows about this module. A program that opens real
backups is built without it.
"""

import json
import os
import sys
from pathlib import Path

from recovery.__main__ import main
from recovery.flow import Flow
from recovery.page import BOLD, PLAIN
from recovery.plain import Plain
from recovery.shares import printed
from recovery.styled import Styled

DEMO = json.loads(Path(os.environ["RECOVERY_DEMO"]).read_text())
WORDS = DEMO["texts"]


class DemoStyled(Styled):
    mark = "DEMO"

    def pick_cards(self, cards: list[str], wanted: int) -> list[int]:
        """Which of the cards lie on the table. None of them is an answer too."""
        self.clear()
        self.keyboard.forget()
        picked, at = [], 0
        self.keys = self._hints("choose", "tick", "continue", "back", "help")
        self.keys[1] = self.keys[1][0], WORDS["add"]
        try:
            while True:
                self.blocks = [
                    ([WORDS["cards"]], BOLD),
                    ([WORDS["howto"].replace("{wanted}", str(wanted))], PLAIN),
                    (
                        [
                            f"{'▶' if n == at else ' '} "
                            f"[{'x' if n in picked else ' '}] {card} ..."
                            for n, card in enumerate(cards)
                        ],
                        BOLD,
                    ),
                    ([WORDS["picked"].replace("{count}", str(len(picked)))], PLAIN),
                ]
                key = self._key()
                if key == "enter":
                    return picked
                if key in ("up", "down"):
                    at = (at + (1 if key == "down" else -1)) % len(cards)
                elif key and key.isdecimal() and 1 <= int(key) <= len(cards):
                    at = int(key) - 1
                if key == " " or (key and key.isdecimal()):
                    if at in picked:
                        picked.remove(at)
                    elif len(picked) < wanted:
                        picked.append(at)
        finally:
            self.clear()


class DemoPlain(Plain):
    def pick_cards(self, cards: list[str], wanted: int) -> list[int]:
        self._write(f"DEMO  {WORDS['cards']}")
        for number, card in enumerate(cards, 1):
            self._write(f"{number}  {card} ...")
        answer = self.ask(WORDS["plain"].replace("{wanted}", str(wanted)))
        numbers = {int(word) - 1 for word in answer.split() if word.isdecimal()}
        return sorted(number for number in numbers if number in range(len(cards)))[
            :wanted
        ]


class DemoFlow(Flow):
    picked = None

    def new_card(self):
        card = super().new_card()
        cards = [printed(self.shares, share) for share in DEMO["cards"]]
        if self.picked is None:
            # Label, number and the first group are enough to tell them apart.
            names = [f"{lines[0]} {lines[1][:4]}" for lines in cards]
            chosen = self.ui.pick_cards(names, self.shares["threshold"])
            self.picked = [cards[number] for number in chosen]
        if self.picked:
            card.paste("\n".join(self.picked.pop(0)))
        return card

    def read_shares(self) -> None:
        super().read_shares()
        # Another set of cards gets chosen anew.
        self.picked = None

    def show_address(self) -> None:
        super().show_address()
        self.ui.announce(f"DEMO  {WORDS['login']}")


if __name__ == "__main__":
    sys.exit(main(DemoStyled, DemoPlain, DemoFlow))
