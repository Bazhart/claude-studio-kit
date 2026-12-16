---
name: instagram-saves-to-claude
description: >
  Pull an Instagram saved collection into Claude as local, workable data so you can
  actually BUILD with the things you save. Use this whenever the user wants to use,
  work with, organize, analyze, or "do something with" their Instagram saved posts
  or saved collections/folders — e.g. "link my saved instagram", "I saved a bunch of
  restaurants/outfits/recipes/posters, let's make something", "pull my 'inspo'
  collection", "turn my saves into X", "what did I save in my travel folder". It
  connects to the user's own logged-in Instagram (their own Chrome profile, no
  passwords), lists their saved collections, and downloads each post's caption AND
  every carousel image (the important detail is usually printed on the image, not in
  the caption). The output — a JSON of posts plus all the images — is raw material
  for any downstream project (maps, mood boards, trip plans, shopping lists, research
  briefs). For turning the result into an interactive map specifically, hand off to
  the companion skill `instagram-saves-to-map`.
---

# Instagram saves → Claude

Your saved posts shouldn't rot in a folder. This skill brings a saved collection
into Claude as data + images you can build anything from.

This runs in Claude Code (it drives Chrome and runs Node). If it's the user's first
time, read `references/setup.md` and walk them through the one-time setup — it lists
every install.

## Step 0 — Preflight (check installs)

```bash
# 1) Chrome debugging endpoint up?
curl -s --max-time 4 http://127.0.0.1:9222/json/version >/dev/null && echo "chrome ok" || echo "chrome DOWN"
# 2) Node CDP client installed?
node -e "require('chrome-remote-interface')" 2>/dev/null && echo "node ok" || echo "node MISSING -> npm install chrome-remote-interface"
```

If Chrome is DOWN, launch a dedicated debugging profile (Chrome 136+ needs its own `--user-data-dir`):

```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  --remote-debugging-port=9222 --user-data-dir="$HOME/.ig-saves-profile" \
  --no-first-run --no-default-browser-check about:blank >/tmp/ig-chrome.log 2>&1 &
```

Then: "Log into Instagram in the new Chrome window, then say go." Never type their
password — they log in themselves. The login persists in that profile.

If the Node client is missing: `npm install chrome-remote-interface` (run the scripts
from a folder where it resolves, or install globally and set `NODE_PATH`).

## Step 1 — List their saved collections

```bash
node SKILL_DIR/scripts/list-collections.js
```

Prints the detected username and every saved collection with its URL path + id. Show
the list and ask which one to pull. (The scraper also accepts a profile path like
`/<handle>/` or a single `/p/<id>/` — anything with a grid of posts.)

## Step 2 — Pull the collection

```bash
node SKILL_DIR/scripts/scrape-collection.js --path "/<user>/saved/<name>/<id>/" --out "<slug>" --max 60
```

Writes:
- `out/<slug>.json` — one record per post (url, author, caption, date, type, slide count)
- `out/<slug>-images/<postIdx>/sNN.jpg` — every carousel slide, full resolution

Why download all slides: the cover image is rarely the informative one. The address,
menu, line-up, price, or detail is usually on a later slide. Pull them all so you can
read them.

Useful instincts:
- **Roundup posts are jackpots.** A single saved "best X in {city}" carousel can hold
  dozens of items across its slides.
- **"(part 1)… more soon"** in a caption → scrape the author's profile
  (`--path "/<author_handle>/"`) for the follow-up posts; they add a lot.
- Instagram throttles fast scraping. If you hit "please wait", pause and rerun with a
  smaller `--max`.

## Step 3 — Read the images, then build

Open the downloaded slides with your vision and pull out whatever the user's project
needs (addresses, names, prices, dates, ingredients…). Captions help, but the images
carry the real detail — don't skip them.

Then propose what to make from it, matched to the collection:
- posters/events/venues → an interactive map (use `instagram-saves-to-map`)
- restaurants/cafés → a map or a ranked shortlist
- outfits/products → a shopping list with links
- recipes → a consolidated cookbook / grocery list
- travel spots → a day-by-day itinerary

Keep it honest: when an image is unreadable or a detail isn't shown, say so rather
than inventing it.

## Privacy

Everything goes through the user's own Instagram login in their own Chrome profile.
Never request or enter their password. The scraped JSON and images stay local — don't
upload them anywhere unless the user explicitly asks.
