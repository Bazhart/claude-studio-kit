"""Turning a Gutenberg file into clean lines of English.

Pure functions over strings: no catalogue, no filesystem, no notion of what a
book is. Both kinds of source and the feed all lean on these, which is why they
live apart from any of them.
"""
import re, statistics

def body(raw):
    s = re.search(r"\*\*\* ?START OF (THE|THIS) PROJECT GUTENBERG[^\n]*\n", raw)
    e = re.search(r"\*\*\* ?END OF (THE|THIS) PROJECT GUTENBERG", raw)
    return raw[s.end() if s else 0: e.start() if e else len(raw)].replace("\r", "")

def blocks_of(text):
    out = []
    for b in re.split(r"\n[ \t]*\n", text):
        lines = [l.rstrip() for l in b.split("\n") if l.strip()]
        if lines: out.append(lines)
    return out

SMALL = {"a","an","and","as","at","but","by","for","in","of","on","or","the","to","with","from"}
def titled(s):
    s = s.strip().rstrip(".:").strip()
    if s.upper() != s:
        return re.sub(r"^(CHAPTER|BOOK|PART|CANTO)\b", lambda m: m.group(1).title(), s)
    words = s.lower().split()
    out = []
    for i, w in enumerate(words):
        if re.fullmatch(r"[ivxlc]+[.,]?", w): out.append(w.upper()); continue
        out.append(w if (i and w in SMALL and not words[i-1].endswith('.')) else w[:1].upper() + w[1:])
    return " ".join(out)

def clean(s):
    s = re.sub(r"_([^_]+)_", r"\1", s)                    # _italics_
    s = re.sub(r"\[(?:Footnote|Illustration|Sidenote)[^\]]*\]", "", s)
    s = re.sub(r"\[\d+\]|\{\d+\}", "", s)                  # [12] {3}
    s = re.sub(r"\((?:ll?\.|l\.)\s*[\d\-–, ]+\)", "", s)   # (ll. 1-10)
    s = re.sub(r"(?<=[a-z.,;:!?’”])\(\d{1,3}\)", "", s)     # word(3)
    s = re.sub(r"\{([^}]*)\}", r"\1", s)                  # Riley's {supplied} words
    s = s.replace("--", "—")
    s = re.sub(r"^\((Str|Ant|Epode|Antistr|Strophe|Antistrophe)\.?\s*\d*\)\s*", "", s)
    s = re.sub(r"(\w) '(m|s|ll|d|ve|re)\b", r"\1'\2", s)  # I 'm → I'm
    s = re.sub(r"'t is\b", "'tis", s)
    s = re.sub(r"[ \t]+", " ", s)
    return s.strip()

def words(s): return len(re.findall(r"[A-Za-z’']+", s))

def pick(bs, rx, nth=1, flags=0, after=0):
    if not rx: return None
    hits = [i for i, b in enumerate(bs) if i >= after and len(b) == 1 and re.match(rx, b[0].strip(), flags)]
    if not hits: return None
    return hits[nth - 1] if nth > 0 else hits[nth]

def split_verse(lines, lo, hi):
    """Break a long run of verse at lines that end a sentence."""
    out, cur = [], []
    for l in lines:
        cur.append(l)
        if len(cur) >= hi or (len(cur) >= lo and re.search(r"[.!?;:][’”\"']?\)?$", l.strip())):
            out.append(cur); cur = []
    if cur:
        if out and len(cur) < max(3, lo // 3): out[-1] += cur
        else: out.append(cur)
    return out
