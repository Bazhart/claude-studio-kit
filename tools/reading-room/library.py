#!/usr/bin/env python3
"""Build a reader-ready library of full texts from Project Gutenberg.

  in   txt/<gutenberg id>.txt                    (fetched once by fetch.py)
  out  library/index.json                        every book, its sections, word counts
       library/<slug>/<n>.json                   one section = one sitting of reading
       library/feed/<k>.json                     shuffled passages for the feed

This file is the wiring and nothing else: for each book in the catalogue, ask its
source to cut it up, ask the feed which passages survive, hand the result to the
writer. What a book is (lib/catalogue.py), how a kind of text is read
(lib/sources.py), what makes a passage worth quoting (lib/scoring.py) and what
lands on disk (lib/writer.py) each change on their own.

  python3 library.py            build
  python3 library.py --report   build, then print what came out, book by book
"""
import os, random, pathlib, sys

from lib.catalogue import BOOKS
from lib.sources import source_for
from lib.text import words
from lib.writer import LibraryWriter
from lib import feed, report

HERE = pathlib.Path(__file__).parent
SRC = pathlib.Path(os.environ.get("GUTENBERG_TXT") or HERE / "txt")
OUT = pathlib.Path(os.environ.get("LIBOUT") or HERE / "library")
random.seed(1235)          # the same library every time it is built


def gutenberg(i):
    """Where the texts are kept — the one piece of that knowledge in the build."""
    return (SRC / f"{i}.txt").read_text(encoding="utf-8", errors="replace")


def entry_for(cfg, sections):
    """A book's line in index.json: what the app needs to list and open it."""
    return {"slug": cfg["slug"], "title": cfg["title"], "author": cfg["author"], "tr": cfg.get("tr"),
            "year": cfg["year"], "form": cfg["form"], "shelf": cfg.get("shelf"),
            "src": "https://www.gutenberg.org/ebooks/" + str(cfg["id"][0]),
            "words": sum(sum(words(t) for k, t in s["b"]) for s in sections),
            "sections": [[s["t"], sum(words(t) for k, t in s["b"])] for s in sections]}


def main(printing=False, read=gutenberg, out=OUT, books=BOOKS):
    w = LibraryWriter(out); w.reset()
    index, pool = [], []
    for cfg in books:
        src = source_for(cfg)
        sections = src.sections(cfg, read)
        w.sections(cfg["slug"], sections)
        passages = feed.select(cfg, src.candidates(cfg, sections))
        pool.append(passages)
        index.append(entry_for(cfg, sections))
        if printing: report.book(cfg, sections, index[-1], passages)

    mixed = feed.interleave(pool)
    shards = feed.shards(mixed)
    w.feed(shards)
    w.index(index, len(shards), len(mixed))
    files, size = w.tally()
    report.total(index, mixed, shards, files, size)


if __name__ == "__main__":
    main(printing="--report" in sys.argv)
