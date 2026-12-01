# savante002.github.io

My bookshelf: what I'm reading on Kindle and what's ready to read next.

Live page: https://savante002.github.io/books/

## What is here

| Path | What it is |
| --- | --- |
| `books/index.html` | The shelf page. Each cover is a link to the book in the Amazon.ca Kindle store. |
| `books/books.json` | The list of books the page shows. |
| `index.html` | Sends visitors to `books/`. |

## How it stays up to date

`books/books.json` is rewritten every Monday by my scheduled Claude task "Monday book release report", from my private reading tracker. That task changes that one file and nothing else.

## Rules this repo follows

- Nothing here calls the AniList API or reads the AniList site.
- No tokens or secrets.
- Cover images are not stored here. The page loads them from Goodreads.

UNOFFICIAL: a personal page, not affiliated with Amazon, Goodreads or AniList.
