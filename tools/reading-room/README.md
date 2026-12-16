# reading-room

**Build your own library of the classics: full texts cut into one-sitting sections, plus a feed of passages that actually stand on their own.**

54 public-domain works (Marcus Aurelius, Seneca, Laozi, Homer, Dante, Emerson, Nietzsche, Shelley, Wells and more) from Project Gutenberg become:

- `library/index.json`: every book, its sections and word counts
- `library/<book>/<n>.json`: one section is one sitting of reading (about 2,200 words)
- `library/feed/<k>.json`: shuffled, quotable passages, scored so you don't get "And then he said…" out of context, and interleaved so no author runs for long

Then:

- `daily.py` gives one passage a day as plain text, Markdown for newsletters, JSON for apps, or an RSS feed.
- `reader/` is a single-file web reader with three views: Today, Feed and Shelf.

Standard-library Python only. No installs.

## Use it

```bash
python3 fetch.py            # one-time, polite download (~35 MB, 2 s between files)
python3 library.py --report # build the library and print what came out, book by book
python3 daily.py --markdown # today's passage, ready to paste
python3 -m http.server 8000 # then open http://localhost:8000/reader/
```

```bash
python3 daily.py --days 365 --json daily.json                          # a year for an app or widget
python3 daily.py --days 30 --rss daily.xml --link https://YOUR_SITE/   # an RSS feed
```

## Add a book

Add one entry to `lib/catalogue.py`: the Gutenberg ID, where the work starts and ends, and what its headings look like. `python3 inspect_text.py <id>` shows where a text's headings fall to help you write it. Then re-run `fetch.py` and `library.py`. Nothing else changes.

`curated.json` holds hashes of passages that were read by hand and kept. Books listed there use only those; any book you add goes through the scorer in `lib/scoring.py` instead.

## How it's built

| Module | Decides |
|---|---|
| `lib/catalogue.py` | what is in the library |
| `lib/sources.py` | how a kind of text (prose, verse, chapter:verse) is cut up and quoted |
| `lib/scoring.py` | what makes a passage stand alone |
| `lib/feed.py` | which passages survive, and in what order |
| `lib/writer.py` | what lands on disk |

Every edition used is public domain in the US and France (author and translator died in 1955 or earlier).
