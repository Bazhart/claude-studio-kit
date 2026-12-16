"""How good a passage is on its own.

A passage in a feed has no context, so it has to carry itself. This module holds
that judgement and only that: change what the feed rewards here, and nothing
about parsing, ordering or writing moves.
"""
import re
from .text import words

NARRATIVE = ['aeneid', 'apocrypha', 'divine-comedy', 'enuma-elish', 'georgics', 'golden-bough', 'hesiod', 'iliad', 'jewish-war', 'metamorphoses', 'odyssey', 'paradise-lost', 'phaedrus', 'pindar', 'prose-edda', 'republic', 'rewards-and-fairies', 'sophocles', 'wealth-of-nations']
# whole shelves that tell a story: a passage from these has to stand on its own to make the feed
NARRATIVE_FORMS = {'Science fiction', 'Adventure & mystery'}
OPENS_MID = re.compile(r"^[“\"‘'(]?(And|But|Now|So|Then|Thus|Therefore|Wherefore|For|Yet|Or|Nor|Well|No|Yes|Nay|Ay|"
    r"He|She|They|It|This|These|That|Those|His|Her|Their|Its|Here|There|When|While|After|Meanwhile|Hereupon|"
    r"Thereupon|Whereupon|Presently|Several|Having|On this|At this|Accordingly|Hence|Moreover|Besides)\b")
GENERAL = re.compile(r"\b(man|men|mankind|life|soul|mind|truth|virtue|nature|death|die|love|god|lord|wisdom|wise|fool|"
    r"good|evil|happiness|happy|justice|fear|desire|world|heart|always|never|every|whoever|he who|those who|"
    r"nothing|all things|must|ought|shall not|righteous|wicked|joy|sorrow|free|freedom|time|self|beauty)\b", re.I)
TAGS = re.compile(r"\b(said|answered|replied|cried|quoth|spake|asked|rejoined|exclaimed)\b")
def score(t, kind, narrative=False):
    ws = max(1, words(t)); names = 0
    for sent in re.split(r"(?<=[.!?;:])\s+|\n", t):
        toks = re.findall(r"[A-Za-z][A-Za-z’']*", sent)
        names += sum(1 for w in toks[1:] if w[0].isupper() and w not in ("I", "God", "Lord", "LORD", "O", "Heaven", "Nature"))
    sc = 1.3 * len(GENERAL.findall(t)) / (ws / 40) - 14 * names / ws \
         - 3 * bool(OPENS_MID.match(re.sub(r"^[A-Z][A-Z]+[.:]\s+", "", t.strip()))) - 1.6 * len(TAGS.findall(t)) \
         - 2 * bool(re.match(r"^(To conclude|In conclusion|As I have|We may state|Let us take)", t.strip()))
    if kind == "v" and not narrative: sc += 0.8
    return sc

BAD = re.compile(r"Footnote|Illustration|Transcriber|http|Gutenberg|\bp\. \d|\bVol\.|\bibid\b|\bcf\.|^\W*$", re.I)
