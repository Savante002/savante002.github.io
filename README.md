# savante002.github.io

My bookshelf: what I'm reading on Kindle, what's ready next, every series with my progress, and my reading stats.

Live page: https://savante002.github.io/books/

## What is here

| Path | What it is |
| --- | --- |
| `books/index.html` | The page: a status window, the shelves, a page for each series, and the stats. |
| `books/data.json` | Everything the page shows: the series, their books and my progress. |
| `books/fonts/` | The two typefaces, DotGothic16 and M PLUS Rounded 1c, with their licence texts (SIL Open Font License). |
| `tools/sync.py` | Rewrites `books/data.json` from my reading tracker. |
| `index.html` | Sends visitors to `books/`. |

## How it stays up to date

Every Monday my scheduled Claude task "Monday book release report" runs `tools/sync.py` with the current state of my private reading tracker and commits `books/data.json`. That file is the only thing it changes.

```
python3 tools/sync.py books/data.json rows.json
```

`rows.json` is one object per tracker row; the top of `tools/sync.py` describes it. It is never committed.

## Rules this repo follows

- Nothing here calls the AniList API or reads the AniList site.
- No tokens or secrets.
- Cover images are not stored here. The page loads them from Goodreads.
- Time read is an estimate: pages read at 50 pages an hour.

UNOFFICIAL: a personal page, not affiliated with Amazon, Goodreads or AniList.
