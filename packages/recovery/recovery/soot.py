"""Soot sprites in text: a round body with fur, two eyes and thin arms.

A seed decides the fur, the pose and the frame decide arms and eyes. Every
sprite is WIDTH characters wide and HEIGHT lines high.
"""

import random

WIDTH, HEIGHT = 15, 6
ARMS = {
    "calm": ("╶╴", "╶╴"),
    "wave": ("╶╴", "─╯"),
    "carry": ("╰─", "─╯"),
}


def sprite(seed: int, pose: str = "calm", frame: int = 0) -> list[str]:
    fur = random.Random(seed)
    left = "".join(fur.choice("\\|, ") for _ in range(4))
    right = "".join(fur.choice("|/, ") for _ in range(4))
    feet = "".join(fur.choice("'` /|\\") for _ in range(7))
    eyes = "-" if frame % 12 == 11 else "o"
    arms = ARMS[pose]
    if pose == "wave" and frame % 2:
        arms = (arms[0], "─╮")
    top = "┌─────┐" if pose == "carry" else ""
    return [
        top.center(WIDTH),
        f"{left}▄{right}".center(WIDTH) if not top else "│▄▄█▄▄│".center(WIDTH),
        "▟███████▙".center(WIDTH),
        f"{arms[0]}█{eyes}███{eyes}█{arms[1]}".center(WIDTH),
        "▜███████▛".center(WIDTH),
        f"{feet}".center(WIDTH),
    ]
