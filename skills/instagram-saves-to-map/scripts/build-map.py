#!/usr/bin/env python3
"""Build the self-contained sunset map from a geocoded places JSON.

Injects CONFIG + DATA into assets/map-template.html. The template auto-assigns
category colors and filter pills, so you usually only need --title/--subtitle.

Usage:
  python3 build-map.py out/trips-places.json --out out/index.html \
    --title "Mes spots" --subtitle "Paris" [--colors colors.json]

Each place record may use: n/name, a/address, t/time, cat (category for color),
tags (list), lineup (string), link, free (bool), lat, lon, ap, apnote.
Records without lat/lon are dropped (they can't be pinned).
"""
import json, sys, os, argparse

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "..", "assets", "map-template.html")

ap = argparse.ArgumentParser()
ap.add_argument("path")
ap.add_argument("--out", default="out/index.html")
ap.add_argument("--title", default="Map")
ap.add_argument("--subtitle", default="")
ap.add_argument("--zoom", type=float, default=12.2)
ap.add_argument("--colors", default="", help="optional JSON file mapping category -> #hex")
args = ap.parse_args()

raw = json.load(open(args.path))
data, dropped = [], 0
for i, v in enumerate(raw, 1):
    lat, lon = v.get("lat"), v.get("lon")
    if lat is None:
        dropped += 1
        continue
    rec = {
        "i": i,
        "n": v.get("n") or v.get("name") or "",
        "a": v.get("a") or v.get("address") or "",
        "t": v.get("t") or v.get("time") or "",
        "cat": v.get("cat") or v.get("category") or "Autre",
        "tags": v.get("tags") or [],
        "lineup": v.get("lineup") or v.get("ar") or "",
        "lat": lat, "lon": lon,
    }
    for opt in ("link", "ig", "free", "ap", "apnote"):
        if v.get(opt) not in (None, ""):
            rec[opt] = v[opt]
    data.append(rec)

config = {"title": args.title, "subtitle": args.subtitle, "zoom": args.zoom}
if args.colors and os.path.exists(args.colors):
    config["colors"] = json.load(open(args.colors))

html = open(TEMPLATE, encoding="utf-8").read()
html = html.replace("__TITLE__", args.title)
html = html.replace("__CONFIG__", json.dumps(config, ensure_ascii=False))
html = html.replace("__DATA__", json.dumps(data, ensure_ascii=False, separators=(",", ":")))

os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
open(args.out, "w", encoding="utf-8").write(html)
print(f"Wrote {args.out} — {len(data)} places pinned" + (f", {dropped} skipped (no coordinates)" if dropped else ""))
print("Open it in a browser. To share, deploy just this file to Vercel (see SKILL.md Step 6).")
