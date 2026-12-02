# savante002.github.io

My bookshelf: what I'm reading on Kindle, what's ready next, every series with my progress, and my reading stats.

Live page: https://savante002.github.io/books/

## What is here

| Path | What it is |
| --- | --- |
| `books/index.html` | The page: a status window, the shelves, what is coming soon, a log, titles, stats, a page for each series and a recap of each year. Three skins. |
| `books/data.json` | Everything the page shows: the series, their books and my progress. |
| `books/badge.png` | The status window as a picture, for a profile page. Drawn by `tools/sync.py`. |
| `books/icons/`, `books/manifest.webmanifest` | The home-screen icon. |
| `books/fonts/` | The two typefaces, DotGothic16 and M PLUS Rounded 1c, with their licence texts (SIL Open Font License). |
| `tools/sync.py` | Rewrites `books/data.json` from my reading tracker, then redraws the badge. |
| `tools/badge.py`, `tools/pixfont.py` | Draw `books/badge.png`. The letters are DotGothic16 at 16 px, kept as pixels. |
| `tools/icons.py` | Draws the icons. Only needed to change them. |
| `index.html` | Sends visitors to `books/`. |

## How it stays up to date

Every Monday my scheduled Claude task "Monday book release report" runs `tools/sync.py` with the current state of my private reading tracker and commits `books/data.json`. That file is the only thing it changes.

When I finish or start a book, I tell Claude: the tracker is updated, the same script runs, and `books/data.json` and `books/badge.png` are committed together.

```
python3 tools/sync.py books/data.json rows.json
```

`rows.json` is one object per tracker row; the top of `tools/sync.py` describes it. It is never committed.

## The badge

`books/badge.png` shows the level, the totals, the book in progress and the last one finished. On a profile page that takes images, link the picture to the shelf. On AniList that is:

```
[ img400(https://savante002.github.io/books/badge.png) ](https://savante002.github.io/books/)
```

It is pasted there by hand, once. The picture keeps the same address, so the profile shows the new one whenever it is committed again.

## Rules this repo follows

- Nothing here calls the AniList API or reads the AniList site.
- No tokens or secrets.
- Cover images are not stored here. The page loads them from Goodreads.
- Time read is an estimate: pages read at 50 pages an hour.
- The skin a visitor picks is kept in their own browser. Nothing is sent anywhere.

UNOFFICIAL: a personal page, not affiliated with Amazon, Goodreads or AniList.
