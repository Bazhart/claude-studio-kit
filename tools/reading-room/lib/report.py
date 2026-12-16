"""What the build says for itself.

Kept out of the build so that printing more, or printing differently, is never a
reason to touch the code that decides what the library contains.
"""
def book(cfg, sections, entry, feed):
    print(f"\n■ {cfg['slug']:22s} {len(sections):>4} sections {entry['words']:>8,} words · feed {len(feed):>3}")
    print("   " + " | ".join(s["t"][:26] for s in sections[:4]) + (" | …" if len(sections) > 4 else ""))
    for f in feed[:2]:
        print("   » " + f[4].replace("\n", " / ")[:150])

def total(index, mixed, shards, files, size):
    print(f"\nlibrary: {len(index)} books · {sum(len(b['sections']) for b in index)} sections · "
          f"{len(mixed)} feed passages in {len(shards)} shards · {files} files · {size//1024//1024} MB")
