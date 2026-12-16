---
name: instagram-saves-to-map
description: >
  Turn Instagram saves (or any list of places/events) into a gorgeous, shareable
  interactive map — sunset palette, frosted-glass UI, category-colored pins, a detail
  drawer with line-ups, and a public link. Use this whenever the user wants to map out
  saved Instagram posts, plot venues/events/restaurants/parties/galleries on a map,
  "see where all these spots are", build a map to send friends, or visualize a saved
  collection geographically — even without the word "map" (e.g. "where's all this
  stuff", "make something I can share from my saved events"). It reads addresses and
  line-ups off the flyer images (they're rarely in the caption), geocodes them for
  free (no API key), builds a self-contained HTML map (keyless — MapLibre + free
  tiles), and can deploy it to Vercel for a shareable URL. To first pull the saves out
  of Instagram, use the companion skill `instagram-saves-to-claude`; this skill turns
  that scraped data into the map.
---

# Instagram saves → interactive map

Builds the sunset/glass map we want: category-colored glowing pins, a frosted detail
drawer (headliner + line-up + tags + directions), a filter bar, a bottom ticker, and
an optional public link. Keyless — it uses MapLibre GL JS + CARTO's free vector tiles,
so it opens and works with **zero API tokens**.

Runs in Claude Code (Python for geocode/build; optional Vercel CLI to share).

## Step 1 — Get the data

You need a list of places. Two cases:

- **From Instagram saves (typical):** if the user hasn't pulled their collection yet,
  use the companion skill `instagram-saves-to-claude` first — it scrapes a saved
  collection into `out/<slug>.json` plus all the flyer images. Then come back here.
- **Already have addresses:** any JSON array works (see schema below).

## Step 2 — Read the flyers into a places list (the important part)

Open the downloaded slide images with your vision and read each one. **Addresses,
times, and line-ups are almost always printed on the image, not in the caption** —
this is the whole reason the map ends up rich. Build a JSON array `out/<slug>-places.json`
where each item is:

```
name      — venue/event name (flyer headline)
address   — street + number + postal/city as printed (keep a bare venue name if that's all)
time      — hours / date if shown
cat       — a short category you assign for color-coding (music genre, cuisine,
            "bar"/"club"/"gallery"… whatever fits the collection)
tags      — 1–3 extra descriptors (optional)
lineup    — performers/chefs/details listed on the flyer, comma- or slash-separated (optional)
link      — the Instagram post URL (optional)
free      — true/false if the flyer states free vs ticketed (optional)
```

Leave a field empty rather than inventing it; if an image is unreadable, say so. Pick a
small, consistent set of `cat` values for the whole collection — these become the
colored pins and filter pills.

## Step 3 — Geocode

```bash
python3 SKILL_DIR/scripts/geocode.py out/<slug>-places.json --city "Paris" --country "France"
```

Adds `lat`/`lon` via OpenStreetMap Nominatim (free, no key, ~1 req/sec). For addresses
that don't resolve (vague venue names, "secret location", roaming events), set
approximate coordinates yourself and mark the record `"ap": true` with an `"apnote"` —
the map renders those as dashed pins so they read as approximate, not exact.

## Step 4 — Build the map

```bash
python3 SKILL_DIR/scripts/build-map.py out/<slug>-places.json \
  --out out/index.html --title "My title" --subtitle "Subtitle"
```

Injects the data into `assets/map-template.html`. Category colors and filter pills are
auto-derived; free venues get a gold ring; clicking a pin flies to it and opens the
drawer. Open `out/index.html` to check (or `python3 -m http.server` if `file://` is
fussy about tiles). Visual tweaks (palette, basemap, copy) live in
`assets/map-template.html`.

## Step 5 — Deploy a shareable link (optional)

If the user wants a link to send friends, deploy the single `index.html` to Vercel.
Full install + commands are in `references/deploy.md`. The short version:

```bash
mkdir -p out/deploy && cp out/index.html out/deploy/index.html   # ONLY the html — never the scraped data
cd out/deploy && vercel deploy --prod --yes
```

Confirm the public URL returns 200 without a login wall so friends can actually open it.
Deploying publishes public content — only do it when the user asks.

## Honesty

The map is only as good as the flyers. Tell the user which spots you couldn't read or
geocode (they show as approximate/dashed or get dropped) instead of faking precision.
