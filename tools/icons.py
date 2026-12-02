#!/usr/bin/env python3
"""Draw the home-screen icons in books/icons/: a row of books on a shelf over an XP bar.

    python3 tools/icons.py books/icons

Run it again only to change the icon. Standard library only.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from badge import Canvas, DEEP, DIM, FRAME, GOLD, GOLD_DIM, WIN_A, WIN_B  # noqa: E402

MANA = (125, 226, 255)
SIZES = (180, 192, 512)

# The picture on a 32 by 32 grid: (x, y, width, height, colour).
BOOKS = [
    (5, 8, 4, 13, GOLD), (5, 10, 4, 1, GOLD_DIM), (5, 18, 4, 1, GOLD_DIM),
    (10, 6, 3, 15, FRAME), (10, 9, 3, 2, WIN_A),
    (14, 10, 5, 11, MANA), (14, 12, 5, 1, DEEP), (14, 18, 5, 1, DEEP),
    (20, 7, 3, 14, DIM), (20, 10, 3, 2, DEEP),
    (24, 11, 3, 10, GOLD), (24, 13, 3, 1, GOLD_DIM),
]
SHELF = (4, 21, 24, 2, FRAME)
BAR = [(4, 25, 24, 4, FRAME), (4.75, 25.75, 22.5, 2.5, DEEP), (4.75, 25.75, 14, 2.5, GOLD)]


def draw(size):
    c = Canvas(size, size)
    c.round_rect(0, 0, size, size, 0, WIN_A, WIN_B)
    unit = size / 32.0
    for x, y, w, h, rgb in BOOKS + [SHELF] + BAR:
        x0, y0 = int(round(x * unit)), int(round(y * unit))
        c.rect(x0, y0, int(round((x + w) * unit)) - x0, int(round((y + h) * unit)) - y0, rgb)
    return c


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    os.makedirs(argv[1], exist_ok=True)
    for size in SIZES:
        path = os.path.join(argv[1], "icon-%d.png" % size)
        print(path, "written" if draw(size).save(path) else "unchanged")


if __name__ == "__main__":
    main(sys.argv)
