"""Reading one share, line by line as it is printed on its card."""

import re


class ShareError(Exception):
    """The line cannot belong to a share. The text never quotes the line."""


class Share:
    """Collects the lines of one card until all digits are there."""

    def __init__(self, digits: int):
        self.expected = digits
        self.number = None
        self.digits = ""

    @property
    def missing(self) -> int:
        return self.expected - len(self.digits)

    @property
    def complete(self) -> bool:
        return self.number is not None and self.missing == 0

    def add(self, line: str) -> None:
        line = re.sub(r"\s", "", line).lower()
        number = self.number
        if number is None:
            start = re.match(r"(?:breakglass-)?([1-9])-", line)
            if not start:
                raise ShareError(
                    "Die erste Zeile beginnt mit breakglass, Strich, Nummer, Strich."
                )
            number = int(start[1])
            line = line[start.end() :]
        wrong = re.search(r"[^0-9a-f]", line)
        if wrong:
            raise ShareError(
                f"Das {wrong.start() + 1}. Zeichen gibt es auf der Karte nicht. "
                "Es gibt nur Ziffern und die Buchstaben a bis f."
            )
        if len(line) > self.missing:
            raise ShareError(
                f"Das sind {len(line) - self.missing} Zeichen zu viel für diese Karte."
            )
        self.number = number
        self.digits += line

    def __str__(self) -> str:
        return f"{self.number}-{self.digits}"
