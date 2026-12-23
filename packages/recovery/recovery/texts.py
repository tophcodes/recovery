"""The words of the programs, in the language of the configuration."""

from datetime import datetime


class Texts:
    def __init__(self, table: dict[str, str], **always):
        self.table = table
        # Values that every text may use.
        self.always = {"yes": table["yes"], "no": table["no"]} | always

    def __call__(self, key: str, **values) -> str:
        text = self.table[key]
        for name, value in (self.always | values).items():
            text = text.replace(f"{{{name}}}", str(value))
        return text

    def date(self, moment: datetime) -> str:
        return moment.astimezone().strftime(self.table["date"])
