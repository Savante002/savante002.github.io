#!/usr/bin/env python3
"""Update books/data.json from the reading tracker.

    python3 tools/sync.py books/data.json rows.json [--today YYYY-MM-DD]

rows.json is a list with one object per tracker row:

    series       the series name, exactly as the tracker writes it
    status       Ready, Reading, Caught up, Not started or To check
    last_read    number of the last book read, or null
    reading      number of the book in progress, or null
    latest_out   number of the latest book that is out, or null if unknown
    author       author name
    activity     "YYYY-MM-DD" of the last activity, or null
    public       false keeps the series off the page (it is only counted)
    kindle_url   Kindle link of the book in progress or up next, or null
    shelf_cover  cover image URL of that same book, or null
    pages_read   rows with public=false only: pages read in the series so far
    progress     optional: how far along the book in progress is, in percent (1 to 99)
    books        optional list of books seen this week, each
                 {"n": 18, "title": "", "cover": "https://...", "due": "YYYY-MM-DD",
                  "released": "YYYY-MM-DD", "year": 2027, "pages": 640, "score": 5,
                  "finished": "YYYY-MM-DD", "started": "YYYY-MM-DD", "progress": 40}
                 Only "n" is required. Use it for new releases, announced books,
                 to give the page count of a book just started or finished, and
                 to give the day a book was started or finished when it is not today.
    format, premise, goodreads   only read when the series is new to the page

The script works out each book's state (read, reading, next, out, planned),
keeps what the page already knows about a book, notes the day a book is started
or finished, and refuses to write a file that names a series marked public=false.
It then redraws books/badge.png, the status picture, with tools/badge.py.
"""
import datetime
import json
import os
import re
import sys
import urllib.parse

STATES = ("read", "reading", "next", "out", "planned")
BOOK_FIELDS = ("title", "cover", "due", "released", "year", "pages", "score", "finished", "started", "progress")
DAY = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SEARCH = "https://www.amazon.ca/s?i=digital-text&k="


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def bucket(pages):
    return "s" if pages < 200 else "m" if pages < 400 else "l" if pages < 600 else "xl"


def quote(words):
    return urllib.parse.quote_plus(words)


def shelf_number(row):
    """The book the tracker's Kindle link is for."""
    if row.get("reading"):
        return row["reading"]
    if row["status"] in ("Ready", "Not started"):
        return (row.get("last_read") or 0) + 1
    return None


def sync(data, rows, today):
    log = []
    by_key = {s["key"]: s for s in data["series"]}
    unlisted = data.setdefault("unlisted", {"books": 0, "pages": 0, "months": {}, "scores": {}, "years": {}, "lengths": {}})
    for part in ("months", "scores", "years", "lengths"):
        unlisted.setdefault(part, {})
    month = today[:7]
    private = [r for r in rows if not r.get("public", True)]

    # A series that was public and is now private leaves the page; its books stay in the totals.
    moved_books = moved_pages = 0
    for r in private:
        s = by_key.pop(r["series"], None)
        if not s:
            continue
        data["series"].remove(s)
        for b in s["books"]:
            if b.get("state") != "read":
                continue
            moved_books += 1
            moved_pages += b.get("pages", 0)
            m = unlisted["months"].setdefault(b.get("read") or month, [0, 0])
            m[0] += 1
            m[1] += b.get("pages", 0)
            if b.get("score"):
                unlisted["scores"][str(b["score"])] = unlisted["scores"].get(str(b["score"]), 0) + 1
            if b.get("year"):
                unlisted["years"][str(b["year"])] = unlisted["years"].get(str(b["year"]), 0) + 1
            if b.get("pages"):
                unlisted["lengths"][bucket(b["pages"])] = unlisted["lengths"].get(bucket(b["pages"]), 0) + 1
        log.append("a series left the page and is now only counted")
    unlisted["books"] += moved_books
    unlisted["pages"] += moved_pages

    # Books finished in private series since last time.
    want_books = sum(r.get("last_read") or 0 for r in private)
    extra = want_books - unlisted["books"]
    have_pages = all(isinstance(r.get("pages_read"), (int, float)) for r in private)
    extra_pages = (sum(r["pages_read"] for r in private) - unlisted["pages"]) if have_pages and private else 0
    if extra > 0:
        m = unlisted["months"].setdefault(month, [0, 0])
        m[0] += extra
        m[1] += max(extra_pages, 0)
        if extra_pages > 0:
            b = bucket(extra_pages / extra)
            unlisted["lengths"][b] = unlisted["lengths"].get(b, 0) + extra
        log.append("%d more unlisted books counted" % extra)
    elif extra < 0:
        log.append("unlisted books went down by %d: totals lowered, monthly history left as it was" % -extra)
    unlisted["books"] = want_books
    if have_pages and private:
        unlisted["pages"] = max(0, unlisted["pages"] + extra_pages)

    for r in rows:
        if not r.get("public", True):
            continue
        s = by_key.get(r["series"])
        if s is None:
            name = re.sub(r"\s*\((light novel|French Edition)\)$", "", r["series"], flags=re.I)
            s = {"id": slug(name), "key": r["series"], "name": name, "author": r.get("author") or "",
                 "format": r.get("format") or "Novel", "label": "Vol." if (r.get("format") or "") == "Light novel" else "Book",
                 "status": "", "activity": r.get("activity") or today, "premise": r.get("premise") or "",
                 "kindle": "", "books": []}
            if r.get("goodreads"):
                s["goodreads"] = r["goodreads"]
            data["series"].append(s)
            by_key[r["series"]] = s
            log.append("new series: " + name)
        s["author"] = r.get("author") or s["author"]
        s["status"] = r["status"].lower().replace(" ", "-")
        if r.get("activity"):
            s["activity"] = r["activity"]
        s["kindle"] = SEARCH + quote("%s %s" % (s["name"], s["author"]))
        seen = {b["n"]: b for b in (r.get("books") or [])}
        last, reading, latest = r.get("last_read") or 0, r.get("reading"), r.get("latest_out")
        have = {b["n"]: b for b in s["books"]}
        top = max([last, reading or 0, latest or 0, 1] + list(have) + list(seen))
        shelf = shelf_number(r)
        books = []
        for n in range(1, top + 1):
            b = have.get(n, {"n": n})
            for field in BOOK_FIELDS:
                if seen.get(n, {}).get(field) not in (None, ""):
                    b[field] = seen[n][field]
            out = latest is None or n <= latest
            before = b.get("state")
            if n <= last:
                b["state"] = "read"
            elif n == reading:
                b["state"] = "reading"
            elif not out:
                b["state"] = "planned"
            elif n == shelf:
                b["state"] = "next"
            else:
                b["state"] = "out"
            for field in ("finished", "started"):
                if field in b and not DAY.match(str(b[field])):
                    del b[field]
            if b["state"] == "read":
                if before not in (None, "read") and not b.get("finished"):
                    b["finished"] = today
                if not b.get("read"):
                    b["read"] = (b.get("finished") or today)[:7]
            else:
                b.pop("read", None)
                b.pop("finished", None)
            if b["state"] == "reading":
                if before != "reading" and not b.get("started"):
                    b["started"] = today
                if r.get("progress") is not None:
                    b["progress"] = r["progress"]
                share = b.get("progress")
                if isinstance(share, (int, float)) and not isinstance(share, bool) and 0 < share < 100:
                    b["progress"] = int(round(share))
                else:
                    b.pop("progress", None)
            else:
                b.pop("progress", None)
                if b["state"] != "read":
                    b.pop("started", None)
            if b["state"] != "planned" and b.get("due"):
                if b["due"] <= today and not b.get("released"):
                    b["released"] = b["due"]
                del b["due"]
            if n == shelf:
                if r.get("kindle_url"):
                    b["url"] = r["kindle_url"]
                if r.get("shelf_cover") and not b.get("cover"):
                    b["cover"] = r["shelf_cover"]
            if before and before != b["state"]:
                log.append("%s %d: %s -> %s" % (s["name"], n, before, b["state"]))
            elif not before:
                log.append("%s %d: added (%s)" % (s["name"], n, b["state"]))
            books.append(b)
        s["books"] = books
        if len(books) > 1 and not s.get("label"):
            s["label"] = "Vol." if s["format"] == "Light novel" else "Book"

    gone = [k for k in by_key if k not in {r["series"] for r in rows}]
    for k in gone:
        log.append("not in the tracker any more, left as it is: " + by_key[k]["name"])
    data["updated"] = today

    # Never publish a private series.
    text = json.dumps(data, ensure_ascii=False).lower()
    for r in private:
        for needle in (r["series"].lower(), slug(r["series"])):
            if len(needle) > 3 and needle in text:
                raise SystemExit("STOP: a private series would appear in the file. Nothing was written.")
    ids = [s["id"] for s in data["series"]]
    assert len(ids) == len(set(ids)), "two series share an id"
    for s in data["series"]:
        assert all(b["state"] in STATES for b in s["books"])
    return log


def main(argv):
    if len(argv) < 3:
        raise SystemExit(__doc__)
    path, rows_path = argv[1], argv[2]
    today = argv[argv.index("--today") + 1] if "--today" in argv else datetime.date.today().isoformat()
    data = json.load(open(path, encoding="utf-8"))
    rows = json.load(open(rows_path, encoding="utf-8"))
    log = sync(data, rows, today)
    json.dump(data, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    listed = sum(1 for s in data["series"] for b in s["books"] if b["state"] == "read")
    print("\n".join(log) if log else "no book changed state")
    print("series %d | books read %d listed + %d unlisted | updated %s" % (len(data["series"]), listed, data["unlisted"]["books"], today))
    try:  # the data matters more than the picture: a failure here never stops a sync
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import badge
        redrawn = badge.write(data, os.path.join(os.path.dirname(os.path.abspath(path)), "badge.png"), today)
        print("badge.png " + ("redrawn" if redrawn else "unchanged"))
    except Exception as error:
        print("badge.png not redrawn: %s" % error)


if __name__ == "__main__":
    main(sys.argv)
