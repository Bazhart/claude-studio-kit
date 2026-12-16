#!/usr/bin/env python3
"""Download the library's source texts once, politely, from a Project Gutenberg mirror.

The list of books comes from lib/catalogue.py, so adding a book there is all it takes.
Cached: re-running only fetches what is missing. Waits 2 s between downloads.

    python3 fetch.py
    GUTENBERG_TXT=/somewhere/else python3 fetch.py
"""
import os, pathlib, time, urllib.request

from lib.catalogue import BOOKS

HERE = pathlib.Path(__file__).parent
OUT = pathlib.Path(os.environ.get("GUTENBERG_TXT") or HERE / "txt")
UA = "reading-room/1.0 (one-time fetch of public-domain texts)"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ids = sorted({i for b in BOOKS for i in b["id"]})
    for i in ids:
        f = OUT / f"{i}.txt"
        if f.exists() and f.stat().st_size > 1000:
            continue
        url = f"https://gutenberg.pglaf.org/cache/epub/{i}/pg{i}.txt"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                f.write_bytes(r.read())
            print(f"{i:>6}  ok   {f.stat().st_size:>9,} B")
        except Exception as e:  # keep going; a re-run picks up what failed
            print(f"{i:>6}  FAILED  {e}")
        time.sleep(2)
    files = list(OUT.glob("*.txt"))
    print("done:", len(files), "files,", sum(p.stat().st_size for p in files) // 1024 // 1024, "MB")


if __name__ == "__main__":
    main()
