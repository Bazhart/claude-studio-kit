"""The kinds of text the library can read.

A source knows two things about its kind of book and nothing about any other:
how to cut it into sections, and which passages of it could stand alone in the
feed. Those two always have to agree — a chapter-and-verse text sections and
quotes quite differently from a prose work — so they sit together in one class.

Supporting a new kind of text is a new class and one line in SOURCES; no
existing branch is touched, and no caller learns a new name.

Sources are handed a `read(gutenberg_id) -> str` function rather than a path, so
they carry no opinion about where the texts are kept and a test can feed them
a string.
"""
import re, statistics
from .text import body, blocks_of, titled, clean, words, pick, split_verse
from .scoring import BAD

SITTING = 2200          # words per section before it is split into parts


class Source:
    """One kind of text: how it is cut up, and what of it can stand alone."""
    def sections(self, cfg, read):   raise NotImplementedError
    def candidates(self, cfg, secs): raise NotImplementedError


class BookSource(Source):
    """An ordinary work: headings, prose and verse, cut into sittings."""

    def sections(self, cfg, read):
        raw = "\n\n".join(body(read(i)) for i in cfg["id"])
        bs = blocks_of(raw)
        fl = cfg.get("flags", 0)
        s = pick(bs, cfg.get("start"), cfg.get("nth", 1), fl)
        if s is None: s = 0
        e = pick(bs, cfg.get("end"), cfg.get("endnth", 1), fl, after=s + 1)
        if cfg.get("after_end") and e is not None:          # a second work after THE END
            a = pick(bs, cfg["after_end"], -1, fl, after=e)
            seq = bs[s:e] + (bs[a:] if a is not None else [])
        else:
            seq = bs[s:e if e is not None else len(bs)]
        head = re.compile(cfg["head"], fl) if cfg.get("head") else None
        skip = re.compile(cfg["skip"]) if cfg.get("skip") else None
        drop = re.compile(cfg["drop"]) if cfg.get("drop") else None
        nofeed = re.compile(cfg["nofeed"]) if cfg.get("nofeed") else None
        dropb = re.compile(cfg["dropblock"]) if cfg.get("dropblock") else None

        sections, cur, skipping, lastminor = [], None, False, ""
        def new(title):
            nonlocal cur
            cur = {"t": title, "b": [], "feedok": []}
            sections.append(cur)
        new(cfg["title"])
        for lines in seq:
            if dropb and dropb.match(lines[0].strip()): continue
            one = lines[0].strip() if len(lines) == 1 else None
            if one and head and head.match(one):
                skipping = False; new(titled(one)); continue
            if (not one and head and len(lines) <= 3 and head.match(lines[0].strip())
                    and all(len(l.strip()) <= 72 for l in lines)):
                skipping = False; new(titled(" ".join(l.strip() for l in lines))); continue
            if one and skip and skip.match(one):
                skipping = True; continue
            is_minor = one is not None and len(one) <= 72 and not re.search(r"[,;]$", one) and (
                one.upper() == one or re.match(r"^[IVXLC]+\.\s", one)) and words(one) <= 12
            if skipping:
                if is_minor and not skip.match(one): skipping = False
                else: continue
            if one and drop and drop.match(one): continue
            if is_minor:
                if cfg.get("drama") and re.fullmatch(r"[A-Z][A-Z .’'\-]{1,28}\.", one):
                    cur["b"].append(["s", titled(one)]); cur["feedok"].append(False); continue
                cur["b"].append(["h", titled(one)]); cur["feedok"].append(False); lastminor = one; continue
            lens = [len(l.strip()) for l in lines]
            v = cfg.get("verse")
            isverse = v is True or (v == "auto" and len(lines) >= 2 and statistics.median(lens) < 52 and max(lens) < 72)
            if cfg.get("stripnums"):
                lines = [re.sub(r"^\s*\d+\.\s+", "", l).replace(" (?)", "") for l in lines]
            if isverse:
                if cfg.get("drama") and re.fullmatch(r"[A-Z][A-Z .’'\-]{1,28}\.", lines[0].strip()):
                    cur["b"].append(["s", titled(lines[0])]); cur["feedok"].append(False); lines = lines[1:]
                    if not lines: continue
                for chunk in (split_verse(lines, 30, 48) if len(lines) > 60 else [lines]):
                    cur["b"].append(["v", "\n".join(clean(l) for l in chunk)])
                    cur["feedok"].append(not (nofeed and nofeed.match(lastminor)))
                lastminor = ""; continue
            else:
                if cfg.get("dropprose"): continue
                txt = clean(" ".join(l.strip() for l in lines))
                cur["b"].append(["p", txt])
            cur["feedok"].append(not (nofeed and nofeed.match(lastminor)))
            lastminor = ""

        # fold slivers (a title repeated above an epigraph) into the next section
        merged = []
        for sec in sections:
            w = sum(words(t) for k, t in sec["b"])
            if merged and w < 60 and not merged[-1].get("_carry"):
                sec["_carry"] = True
            if merged and merged[-1].get("_carry"):
                prev = merged.pop(); sec["b"] = prev["b"] + sec["b"]; sec["feedok"] = prev["feedok"] + sec["feedok"]
            if sum(words(t) for k, t in sec["b"]) or not merged: merged.append(sec)
        sections = [x for x in merged if any(k in "pv" for k, _ in x["b"])]
        return split_sittings(sections)

    def candidates(self, cfg, sections):
        cands = []
        kinds = cfg.get("kinds", "pv")
        def prose_ok(t):
            w = words(t); caps = re.findall(r"\b[A-Za-z][a-z’']*\b", t)
            titlecase = caps and sum(c[0].isupper() for c in caps) / len(caps) > 0.5
            return (38 <= w <= 175 and re.match(r"^((\d+|[IVXLC]+)\.\s+)?[“\"‘'(A-Z]", t) and t[-1] in ".!?”\"’"
                    and sum(ch.isdigit() for ch in t) < 8 and t.upper() != t and not titlecase)
        for si, sec in enumerate(sections):
            bl, ok, i, speaker = sec["b"], sec["feedok"], 0, None
            while i < len(bl):
                k, t = bl[i]
                if k == "s": speaker = t; i += 1; continue
                if k == "h" or not ok[i] or BAD.search(t): speaker = None; i += 1; continue
                if k == "p" and "p" in kinds and prose_ok(t):
                    rec = [cfg["slug"], si, i, "p", re.sub(r"^(\d+|[IVXLC]+)\.\s+", "", t), sec["t"]]
                    cands.append(rec + [speaker] if speaker else rec)
                elif k == "v" and "v" in kinds:
                    lines = t.split("\n")
                    if len(lines) > 18:
                        for ch in split_verse(lines, 8, 16):
                            txt = "\n".join(ch)
                            if 14 <= words(txt) <= 170: cands.append([cfg["slug"], si, i, "v", txt, sec["t"]])
                    else:
                        j, group = i, [t]           # gather stanzas until a short poem or a real passage
                        while sum(g.count("\n") + 1 for g in group) < 8 and j + 1 < len(bl) \
                                and bl[j + 1][0] == "v" and ok[j + 1] and bl[j + 1][1].count("\n") < 18:
                            j += 1; group.append(bl[j][1])
                        txt = "\n\n".join(group); nl = sum(g.count("\n") + 1 for g in group)
                        if 4 <= nl <= 22 and 14 <= words(txt) <= 190:
                            rec = [cfg["slug"], si, i, "v", txt, sec["t"]]
                            cands.append(rec + [speaker] if speaker else rec)
                        i = j
                speaker = None; i += 1
        return cands


class BibleSource(Source):
    """A chapter-and-verse text: one section per book, passages are verse runs."""

    def sections(self, cfg, read):
        raw = body(read(cfg["id"][0]))
        lines = raw.split("\n"); books, cur, i = [], None, 0
        while i < len(lines):
            L = lines[i].strip()
            if not L: i += 1; continue
            m = re.match(r"^(\d+):(\d+)\s+(.*)", L)
            if m and cur is not None:
                txt, j = m.group(3), i + 1
                while j < len(lines) and lines[j].strip() and not re.match(r"^\d+:\d+\s", lines[j].strip()):
                    txt += " " + lines[j].strip(); j += 1
                cur["v"].append((int(m.group(1)), int(m.group(2)), clean(txt))); i = j; continue
            j = i + 1
            while j < len(lines) and not lines[j].strip(): j += 1
            if j < len(lines) and lines[j].strip().startswith("1:1 "):
                cur = {"t": short_title(L), "v": []}; books.append(cur)
            i += 1
        sections = []
        for bk in books:
            b, fo, chap = [], [], None
            for c, v, t in bk["v"]:
                if c != chap:
                    chap = c; b.append(["h", f"Chapter {c}"]); fo.append(False)
                b.append(["n", f"{v}\u2002{t}"]); fo.append(True)
            sections.append({"t": bk["t"], "b": b, "feedok": fo, "_verses": bk["v"]})
        return sections

    def candidates(self, cfg, sections):
        cands = []
        want = set(cfg["feedbooks"])
        for si, sec in enumerate(sections):
            if sec["t"] not in want: continue
            vs, bidx = sec["_verses"], [i for i, (k, _) in enumerate(sec["b"]) if k == "n"]
            # every window of two to five verses, the same on every build, so a passage
            # picked by hand is still there the next time the library is made
            for start in range(0, len(vs)):
                c = vs[start][0]
                for n in (2,) if sec["t"] in ("Proverbs",) else (2, 3, 4, 5):
                    run = [x for x in vs[start:start + n] if x[0] == c]
                    if len(run) < n: break
                    text = " ".join(t for _, _, t in run)
                    if 18 <= words(text) <= 120 and text[-1] in ".!?;:" :
                        cands.append([cfg["slug"], si, bidx[start], "p", text, f"{sec['t']} {c}:{run[0][1]}–{run[-1][1]}"])
        return cands


SOURCES = {"book": BookSource(), "bible": BibleSource()}

def source_for(cfg):
    """Which source reads this book. Unknown kinds fail loudly, not silently."""
    return SOURCES[cfg.get("kind", "book")]


# ── the shapes a book is cut into ────────────────────────────────────────
def split_sittings(sections):
    out = []
    for sec in sections:
        total = sum(words(t) for k, t in sec["b"])
        parts = max(1, round(total / SITTING))
        if parts == 1:
            out.append(sec); continue
        target, chunk, fo, acc = total / parts, [], [], 0
        pieces = []
        for (k, t), ok in zip(sec["b"], sec["feedok"]):
            chunk.append([k, t]); fo.append(ok); acc += words(t)
            if acc >= target and len(pieces) < parts - 1 and k in "pv":
                pieces.append((chunk, fo)); chunk, fo, acc = [], [], 0
        if chunk: pieces.append((chunk, fo))
        for i, (c, f) in enumerate(pieces):
            out.append({"t": f"{sec['t']} · {i+1} of {len(pieces)}", "b": c, "feedok": f})
    return out


def short_title(t):
    t = re.sub(r"\s*\[.*?\]|\s*\(.*?\)", "", t).strip()
    n = {"First": "1", "Second": "2", "Third": "3"}
    for rx, f in [
        (r"Called (\w+)$", lambda m: m.group(1)),
        (r"^The Book of Psalms$", lambda m: "Psalms"), (r"^The Proverbs$", lambda m: "Proverbs"),
        (r"^The Song of Solomon$", lambda m: "Song of Solomon"),
        (r"^The Book of the Prophet (\w+)$", lambda m: m.group(1)),
        (r"^The Lamentations of Jeremiah$", lambda m: "Lamentations"),
        (r"^The Gospel According to Saint (\w+)$", lambda m: m.group(1)),
        (r"^The Acts of the Apostles$", lambda m: "Acts"),
        (r"^The (First|Second|Third) Epistle of Paul the Apostle to (?:the )?(\w+)$", lambda m: f"{n[m.group(1)]} {m.group(2)}"),
        (r"^The Epistle of Paul the Apostle to (?:the )?(\w+)$", lambda m: m.group(1)),
        (r"^The (First|Second|Third) (?:General )?Epistle (?:General )?of (\w+)$", lambda m: f"{n[m.group(1)]} {m.group(2)}"),
        (r"^The (?:General )?Epistle (?:General )?of (\w+)$", lambda m: m.group(1)),
        (r"^The Revelation of Saint John the Divine$", lambda m: "Revelation"),
        (r"^The (First|Second) Book of (?:the )?(\w+)$", lambda m: f"{n[m.group(1)]} {m.group(2)}"),
        (r"^The Book of (\w+)$", lambda m: m.group(1)),
        (r"^The Wisdom of Solomon$", lambda m: "Wisdom of Solomon"),
    ]:
        m = re.search(rx, t)
        if m: return f(m)
    return t
