#!/usr/bin/env python3
"""One passage a day, from the library you built: JSON for apps, RSS for feed readers,
Markdown for newsletters.

Reads library/index.json and library/feed/*.json (made by library.py). The same
library always gives the same schedule, so "today's passage" is stable across
machines and re-runs.

    python3 daily.py                              # today's passage, printed
    python3 daily.py --days 365 --json daily.json # a year of passages for an app
    python3 daily.py --days 30 --rss daily.xml --link https://YOUR_SITE/reader/
    python3 daily.py --date 2027-01-01 --markdown # one day, ready to paste into a newsletter
"""
import argparse, datetime as dt, hashlib, json, os, pathlib, sys
from xml.sax.saxutils import escape

HERE = pathlib.Path(__file__).parent
LIB = pathlib.Path(os.environ.get("LIBOUT") or HERE / "library")


def load(lib):
    idx = json.loads((lib / "index.json").read_text())
    books = {b["slug"]: b for b in idx["books"]}
    passages = []
    for k in range(idx["shards"]):
        passages += json.loads((lib / "feed" / f"{k}.json").read_text())
    if not passages:
        sys.exit("The library has no feed passages. Run library.py first.")
    return books, passages


def entry(books, p, day):
    slug, _sec, _blk, kind, text = p[:5]
    b = books[slug]
    where = p[5] if len(p) > 5 else ""
    return {"date": day.isoformat(), "text": text, "verse": kind == "v",
            "author": b["author"], "title": b["title"], "translator": b.get("tr"),
            "where": where, "source": b["src"]}


def schedule(books, passages, start, days):
    # a fixed, library-dependent shuffle: hash each passage, sort, walk it day by day
    order = sorted(passages, key=lambda p: hashlib.sha1(p[4].encode()).hexdigest())
    epoch = dt.date(2000, 1, 1)
    out = []
    for n in range(days):
        day = start + dt.timedelta(days=n)
        out.append(entry(books, order[(day - epoch).days % len(order)], day))
    return out


def markdown(e):
    quote = "\n".join("> " + line for line in e["text"].split("\n"))
    by = e["author"] + (f", tr. {e['translator']}" if e.get("translator") else "")
    return f"{quote}\n>\n> — **{by}**, *{e['title']}*{(' · ' + e['where']) if e['where'] else ''}\n\n[Read the full text]({e['source']})\n"


def rss(entries, link):
    items = []
    for e in entries:
        pub = dt.datetime.combine(dt.date.fromisoformat(e["date"]), dt.time(6, 0)).strftime("%a, %d %b %Y %H:%M:%S +0000")
        items.append(f"<item><title>{escape(e['author'] + ' — ' + e['title'])}</title>"
                     f"<description>{escape(e['text'])}</description><link>{escape(e['source'])}</link>"
                     f"<guid isPermaLink=\"false\">{e['date']}</guid><pubDate>{pub}</pubDate></item>")
    return ('<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
            f"<title>Reading Room — a passage a day</title><link>{escape(link)}</link>"
            "<description>One public-domain passage a day.</description>" + "".join(items) + "</channel></rss>")


def main():
    ap = argparse.ArgumentParser(description="One passage a day from your reading-room library.")
    ap.add_argument("--date", help="first day, YYYY-MM-DD (default: today)")
    ap.add_argument("--days", type=int, default=1)
    ap.add_argument("--json", metavar="FILE", help="write the schedule as JSON")
    ap.add_argument("--rss", metavar="FILE", help="write an RSS 2.0 feed")
    ap.add_argument("--link", default="https://YOUR_SITE/", help="channel link for --rss")
    ap.add_argument("--markdown", action="store_true", help="print Markdown instead of plain text")
    ap.add_argument("--library", default=str(LIB))
    a = ap.parse_args()

    books, passages = load(pathlib.Path(a.library))
    start = dt.date.fromisoformat(a.date) if a.date else dt.date.today()
    entries = schedule(books, passages, start, a.days)

    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(entries, ensure_ascii=False, indent=1))
        print(f"wrote {len(entries)} days to {a.json}")
    if a.rss:
        pathlib.Path(a.rss).write_text(rss(entries, a.link))
        print(f"wrote {len(entries)} items to {a.rss}")
    if not (a.json or a.rss):
        for e in entries:
            if a.markdown:
                print(markdown(e))
            else:
                print(f"{e['date']}\n\n{e['text']}\n\n  — {e['author']}, {e['title']}\n")


if __name__ == "__main__":
    main()
