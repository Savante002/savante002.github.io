#!/usr/bin/env python3
"""Draw books/badge.png: the reading status as a small image for a profile page.

    python3 tools/badge.py books/data.json [books/badge.png] [--today YYYY-MM-DD]

tools/sync.py calls write() after it updates the data, so the badge follows every sync.
It reads books/data.json and nothing else, and that file never names an unlisted series.
Standard library only: the letters come from tools/pixfont.py.
"""
import datetime
import json
import math
import os
import struct
import sys
import unicodedata
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixfont import BASELINE, CAP_TOP, GLYPHS, HEIGHT  # noqa: E402

# The page's default colours (books/index.html, :root).
DEEP = (6, 8, 34)
WIN_A = (43, 64, 194)
WIN_B = (21, 30, 120)
FRAME = (238, 241, 255)
INK = (246, 247, 255)
DIM = (183, 192, 243)
GOLD = (255, 208, 77)
GOLD_DIM = (217, 166, 34)
DOTS = (128, 142, 226)

# Level reached -> rank letter. Keep in step with RANKS in books/index.html.
RANKS = ((1, "F"), (5, "E"), (10, "D"), (15, "C"), (20, "B"), (25, "A"), (30, "S"), (40, "SS"), (50, "SSS"))


def glyph(ch):
    if ch in GLYPHS:
        return GLYPHS[ch]
    plain = unicodedata.normalize("NFKD", ch)[:1]
    return GLYPHS.get(plain) or GLYPHS["?"]


def advances(text):
    """Each character's advance in font pixels. A comma or point inside a number takes less than a full cell."""
    out = []
    for i, ch in enumerate(text):
        inside = ch in ",." and 0 < i < len(text) - 1 and text[i - 1].isdigit() and text[i + 1].isdigit()
        out.append(5 if inside else glyph(ch)[0])
    return out


def cells(text):
    """Width of a text in font pixels."""
    return sum(advances(text))


class Canvas:
    """An RGBA picture that starts out transparent."""

    def __init__(self, width, height):
        self.w, self.h = width, height
        self.px = bytearray(width * height * 4)

    def row(self, x0, x1, y, rgb):
        if not 0 <= y < self.h:
            return
        x0, x1 = max(0, x0), min(self.w, x1)
        if x1 > x0:
            i = (y * self.w + x0) * 4
            self.px[i:i + (x1 - x0) * 4] = bytes(tuple(rgb) + (255,)) * (x1 - x0)

    def rect(self, x, y, w, h, rgb):
        for yy in range(y, y + h):
            self.row(x, x + w, yy, rgb)

    def round_rect(self, x, y, w, h, r, top, bottom=None):
        """Rounded corners; one colour, or a blend from top to bottom."""
        for j in range(h):
            d = min(j, h - 1 - j)
            inset = r - int(math.sqrt(r * r - (r - d - 0.5) ** 2) + 0.5) if d < r else 0
            rgb = top if bottom is None else tuple(int(round(top[k] + (bottom[k] - top[k]) * j / max(1, h - 1))) for k in range(3))
            self.row(x + inset, x + w - inset, y + j, rgb)

    def text(self, x, y, text, size, rgb):
        """Draw text with the top-left of its cell at (x, y); size is pixels per font pixel. Returns the x after it."""
        for ch, advance in zip(text, advances(text)):
            width, rows = glyph(ch)[1:]
            digits = width // 4
            for j in range(HEIGHT):
                bits = int(rows[j * digits:(j + 1) * digits], 16)
                i = 0
                while bits and i < width:
                    if bits >> (width - 1 - i) & 1:
                        start = i
                        while i < width and bits >> (width - 1 - i) & 1:
                            i += 1
                        self.rect(x + start * size, y + j * size, (i - start) * size, size, rgb)
                    else:
                        i += 1
            x += advance * size
        return x

    def on_line(self, x, baseline, text, size, rgb):
        """Draw text so that its letters sit on the row `baseline`."""
        return self.text(x, baseline - BASELINE * size, text, size, rgb)

    def raw(self):
        stride = self.w * 4
        out = bytearray()
        for y in range(self.h):
            out.append(0)
            out += self.px[y * stride:(y + 1) * stride]
        return bytes(out)

    def png(self):
        def chunk(kind, body):
            return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)
        head = struct.pack(">IIBBBBB", self.w, self.h, 8, 6, 0, 0, 0)
        return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(self.raw(), 9)) + chunk(b"IEND", b"")

    def same_as(self, path):
        """True when the PNG at path, written by this class, already shows this picture."""
        try:
            blob = open(path, "rb").read()
            at, body, head = 8, b"", None
            while at < len(blob):
                size, kind = struct.unpack(">I4s", blob[at:at + 8])
                if kind == b"IHDR":
                    head = blob[at + 8:at + 8 + size]
                if kind == b"IDAT":
                    body += blob[at + 8:at + 8 + size]
                at += 12 + size
            return head == struct.pack(">IIBBBBB", self.w, self.h, 8, 6, 0, 0, 0) and zlib.decompress(body) == self.raw()
        except Exception:
            return False

    def save(self, path):
        """Write the PNG unless the file already shows the same picture. Returns True when it wrote."""
        if self.same_as(path):
            return False
        with open(path, "wb") as f:
            f.write(self.png())
        return True


def fmt(n):
    return "{:,}".format(int(round(n)))


def book_name(series, book):
    return series["name"], (", %s %d" % (series["label"], book["n"]) if series.get("label") else "")


def fit(name, tail, room):
    """name + tail, with the name cut short when the two are wider than `room` font pixels."""
    if cells(name + tail) <= room:
        return name + tail
    dots = "…" if "…" in GLYPHS else "..."
    while name and cells(name.rstrip() + dots + tail) > room:
        name = name[:-1]
    return name.rstrip() + dots + tail


def summary(data, today):
    """The numbers and the two lines the badge shows."""
    unlisted = data.get("unlisted") or {}
    books, pages = unlisted.get("books", 0), unlisted.get("pages", 0)
    last, last_key = None, None
    for s in data["series"]:
        for b in s["books"]:
            if b.get("state") != "read":
                continue
            books += 1
            pages += b.get("pages", 0)
            key = (b.get("finished") or (b.get("read") or "") + "-00", s.get("activity") or "", b["n"])
            if last_key is None or key > last_key:
                last, last_key = (s, b), key
    level = math.isqrt(pages // 100)
    rank = [letter for need, letter in RANKS if level >= need]
    day = datetime.date.fromisoformat(today)
    hold = data.get("hold_days") or 90

    def fresh(s):
        try:
            return (day - datetime.date.fromisoformat(s["activity"])).days <= hold
        except (KeyError, TypeError, ValueError):
            return False

    def newest(status, state, only_fresh):
        found = [s for s in data["series"] if s.get("status") == status and (fresh(s) or not only_fresh)]
        for s in sorted(found, key=lambda s: s.get("activity") or "", reverse=True):
            for b in s["books"]:
                if b.get("state") == state:
                    return s, b
        return None

    lines = []
    now = newest("reading", "reading", True)
    if now:
        name, tail = book_name(*now)
        if now[1].get("progress"):
            tail += " (%d%%)" % now[1]["progress"]
        lines.append(("Reading", name, tail))
    else:
        up = newest("ready", "next", False)
        if up:
            lines.append(("Up next",) + book_name(*up))
    if last:
        lines.append(("Last read",) + book_name(*last))
    return {
        "books": books, "pages": pages, "level": level,
        "hours": pages / float(data.get("pace") or 50),
        "floor": level * level * 100, "next": (level + 1) * (level + 1) * 100,
        "title": (rank[-1] + "-Rank Reader") if rank else "",
        "lines": lines,
    }


def draw(data, today):
    s = summary(data, today)
    width, left, right = 800, 36, 764
    height = 316 + 44 * len(s["lines"]) if s["lines"] else 290
    c = Canvas(width, height)

    # The window, and the title tab that sits on its top edge.
    top = 26
    c.round_rect(0, top, width, height - top, 24, DEEP)
    c.round_rect(4, top + 4, width - 8, height - top - 8, 20, FRAME)
    c.round_rect(8, top + 8, width - 16, height - top - 16, 16, WIN_A, WIN_B)
    label = "Reading status"
    tab = cells(label) * 2 + 48
    c.round_rect(24, 0, tab, 52, 12, FRAME)
    c.round_rect(28, 4, tab - 8, 44, 8, DEEP)
    c.text(48, 4 + 22 - (CAP_TOP + (BASELINE - CAP_TOP) // 2) * 2 - 1, label, 2, INK)

    # Level, title and totals.
    line = 152
    c.on_line(left, line, "Lv", 3, INK)
    number = str(s["level"])
    x = left + cells("Lv") * 3 + 16
    c.on_line(x + 6, line + 6, number, 6, DEEP)
    c.on_line(x, line, number, 6, GOLD)
    x += cells(number) * 6 + 36
    if s["title"]:
        c.on_line(x, line - 46, s["title"], 2, GOLD)
    c.on_line(x, line, "%s books · %s h read" % (fmt(s["books"]), fmt(s["hours"])), 2, INK)

    # XP bar.
    bar_y = 176
    c.round_rect(left, bar_y, right - left, 32, 6, FRAME)
    c.rect(left + 4, bar_y + 4, right - left - 8, 24, DEEP)
    span = right - left - 8
    share = (s["pages"] - s["floor"]) / float(s["next"] - s["floor"])
    fill = max(12, min(span, int(round(span * share))))
    for i in range(fill):
        c.rect(left + 4 + i, bar_y + 4, 1, 24, GOLD if i % 16 < 12 else GOLD_DIM)
    line = 248
    x = c.on_line(left, line, "XP ", 2, DIM)
    x = c.on_line(x, line, fmt(s["pages"]), 2, INK)
    c.on_line(x, line, " / " + fmt(s["next"]), 2, DIM)
    note = "%s to Lv %d" % (fmt(s["next"] - s["pages"]), s["level"] + 1)
    c.on_line(right - cells(note) * 2, line, note, 2, DIM)

    # What is being read, and the last book finished.
    if s["lines"]:
        for i in range(left, right, 8):
            c.rect(i, 268, 4, 4, DOTS)
        line = 316
        room = (right - left) // 2 - 80
        for name, book, tail in s["lines"]:
            c.on_line(left, line, name, 2, DIM)
            c.on_line(left + 160, line, fit(book, tail, room), 2, INK)
            line += 44
    return c


def write(data, path, today=None):
    """Draw the badge for `data` and save it at `path`. Returns True when the file changed."""
    return draw(data, today or datetime.date.today().isoformat()).save(path)


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    today = argv[argv.index("--today") + 1] if "--today" in argv else None
    paths = [a for i, a in enumerate(argv[1:], 1) if not a.startswith("--") and argv[i - 1] != "--today"]
    out = paths[1] if len(paths) > 1 else os.path.join(os.path.dirname(os.path.abspath(paths[0])), "badge.png")
    data = json.load(open(paths[0], encoding="utf-8"))
    print("badge written" if write(data, out, today) else "badge unchanged")


if __name__ == "__main__":
    main(sys.argv)
