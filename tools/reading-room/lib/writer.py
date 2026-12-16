"""The only part of the library that touches the disk.

Everything upstream — catalogue, text, sources, scoring, feed — is pure, so it
can be run and checked without writing a file. What the site finally reads, and
in what shape, is decided here alone.
"""
import json, shutil, pathlib

class LibraryWriter:
    def __init__(self, out):
        self.out = pathlib.Path(out)

    def reset(self):
        if self.out.exists(): shutil.rmtree(self.out)
        (self.out / "feed").mkdir(parents=True)

    def _json(self, path, obj):
        path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")))

    def sections(self, slug, sections):
        """One file per section — one sitting of reading."""
        d = self.out / slug; d.mkdir()
        for n, sec in enumerate(sections):
            self._json(d / f"{n}.json", {"t": sec["t"], "b": sec["b"]})

    def feed(self, shards):
        for k, sh in enumerate(shards):
            self._json(self.out / "feed" / f"{k}.json", sh)

    def index(self, books, shards, passages):
        self._json(self.out / "index.json", {"books": books, "shards": shards, "passages": passages})

    def tally(self):
        files = sum(1 for _ in self.out.rglob("*.json"))
        size = sum(p.stat().st_size for p in self.out.rglob("*.json"))
        return files, size
