"""Choosing and ordering the passages you scroll.

Where a passage comes from is the source's business and how good it is, is the
scorer's; this module only decides which candidates survive, in what order, and
how they are cut into shards. It works the same for every kind of book, which is
why it knows about none of them.
"""
import hashlib, json, os, random, re
from .scoring import score, NARRATIVE, NARRATIVE_FORMS

# Every passage the scorer once let into the feed was read by hand, and only the ones that
# stand on their own were kept: book -> hashes of the kept texts. A book listed here takes
# exactly those (an empty list means none of it reads well out of context); a book that
# isn't, say one added since, still goes through the scorer.
CURATED = json.load(open(os.path.join(os.path.dirname(__file__), "..", "curated.json")))

def key(text):
    return hashlib.sha1(text.encode()).hexdigest()[:10]

def tidy(text):
    """A verse section's bare number ('7', 'IV') on a line of its own means nothing in the feed."""
    return re.sub(r"(^|\n)(\d+|[IVXLC]+)\.?\n", r"\1", text)

def select(cfg, cands):
    """The hand-picked passages if this book was read, else the scorer's best; shuffled."""
    hand = CURATED.get(cfg["slug"])
    if hand is not None:
        keep = set(hand)
        best = [c for c in cands if key(c[4]) in keep]
        if len(best) < len(keep):
            print(f"  ! {cfg['slug']}: {len(keep) - len(best)} hand-picked passages no longer in the text")
    else:
        best = scored(cfg, cands)
    for c in best: c[4] = tidy(c[4])
    random.shuffle(best)
    return best

def scored(cfg, cands):
    """Rank a book's candidates, drop the weak ones, keep its cap."""
    narr = cfg["slug"] in NARRATIVE or cfg.get("form") in NARRATIVE_FORMS
    novel = cfg.get("form") in NARRATIVE_FORMS
    ranked = sorted(cands, key=lambda c: score(c[4], c[3], narr), reverse=True)
    if narr:
        # a novel's paragraphs lean on the scene around them far more than an epic's or an
        # essay's do, so only its most reflective few — the ones that read like a thought — get in
        bar = 2.0 if novel else 1.0
        ranked = [c for c in ranked if score(c[4], c[3], narr) > bar]
    return ranked[:min(cfg["cap"], 12) if novel else cfg["cap"]]

def interleave(pool):
    """One long feed out of many books, never running one author for long."""
    mixed, last = [], None
    while any(pool):
        live = [p for p in pool if p and p is not last] or [p for p in pool if p]
        pick_ = random.choices(live, weights=[len(p) for p in live])[0]
        mixed.append(pick_.pop()); last = pick_
    return mixed

SHARD = 120

def shards(mixed):
    """Cut the feed into files small enough for the phone to fetch one at a time."""
    return [mixed[i:i + SHARD] for i in range(0, len(mixed), SHARD)]
