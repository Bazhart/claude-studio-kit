"""Show where a Gutenberg text's headings fall, to help write its catalogue entry.

    python3 inspect_text.py 2680 1497
"""
import os,re,sys,pathlib
SRC=pathlib.Path(os.environ.get("GUTENBERG_TXT") or pathlib.Path(__file__).parent/"txt")
HEAD=re.compile(r"^\s*(BOOK|CHAPTER|CANTO|PART|LETTER|ESSAY|ODE|SECTION|BK\.|TABLET|THE [A-Z]+ BOOK|[IVXLC]{1,7}\.?|[A-Z][A-Z ,.'’\-]{3,60})\s*[.:]?\s*([IVXLC0-9]+[.:]?)?\s*$")
def body(t):
    s=re.search(r"\*\*\* ?START OF (THE|THIS) PROJECT GUTENBERG[^\n]*\n",t)
    e=re.search(r"\*\*\* ?END OF (THE|THIS) PROJECT GUTENBERG",t)
    return t[s.end() if s else 0 : e.start() if e else len(t)]
for i in sys.argv[1:]:
    raw=(SRC/f"{i}.txt").read_text(encoding="utf-8",errors="replace")
    tr=re.search(r"^(Translator|Author|Editor):\s*(.+)$",raw,re.M)
    title=re.search(r"^Title:\s*(.+)$",raw,re.M)
    b=body(raw).split("\n"); n=len(b)
    heads=[(k,l.strip()) for k,l in enumerate(b) if l.strip() and len(l.strip())<60 and HEAD.match(l) and not re.match(r"^\s*[IVXLC]{1,7}\.?\s*$",l) or re.match(r"^\s*(BOOK|CHAPTER|CANTO|LETTER|ODE)\b",l.strip(),re.I) and len(l.strip())<60]
    print(f"\n===== {i} · {title.group(1)[:50] if title else '?'} · {tr.group(0)[:60] if tr else ''} · {n} lines")
    show=heads[:9]+([("…","…")] if len(heads)>13 else [])+heads[-4:]
    for k,h in show:
        pct = f"{100*k//n:>3}%" if k!="…" else "    "
        print(f"   {pct} {str(k):>6}  {h[:58]}")
