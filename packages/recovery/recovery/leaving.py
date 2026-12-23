"""How the reader gets away from a page. Every display raises these."""


class Leave(Exception):
    """Back to the room before, or out of the program."""

    def __init__(self, quits: bool = False):
        super().__init__()
        self.quits = quits


class WantsPlain(Exception):
    """The window is too small, and the reader takes lines of text instead."""
