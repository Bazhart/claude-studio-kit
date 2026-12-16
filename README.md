# claude-studio-kit

**The Claude Code skills and small tools I use for music, growth and writing work, packaged so you can install them in one command.**

Agents that research a scene, verify leads, map where things are happening, watch a video so you don't have to, and write like a person. Plus a few sharp tools that do one job well.

```bash
git clone https://github.com/Bazhart/claude-studio-kit.git
cd claude-studio-kit && ./install.sh
```

Start a new Claude Code session and the skills are live.

---

## Skills

| Skill | Use it when you say… | What it does |
|---|---|---|
| [`instagram-saves-to-claude`](skills/instagram-saves-to-claude) | "pull my *inspo* collection", "I saved a bunch of venues, let's use them" | Reads your own Instagram saved collections (through your logged-in Chrome, no passwords) and downloads each post's caption and every carousel image as local data |
| [`instagram-saves-to-map`](skills/instagram-saves-to-map) | "where are all these spots?", "make a map I can send friends" | Turns saved posts or any list of places into a shareable interactive map. It reads addresses off flyer images, geocodes for free and deploys to a public link |
| [`ig-handle-verifier`](skills/ig-handle-verifier) | "these handles look fake", "qualify these leads" | Checks every Instagram handle in a lead spreadsheet with parallel web-search agents, fixes the fabricated ones and drops what can't be verified |
| [`watch`](skills/watch) | "watch this video and tell me…" | Downloads a video, pulls frames and a transcript, and hands both to Claude. *Third-party (MIT), see credits* |
| [`humanizer`](skills/humanizer) | "make this sound less like AI" | Rewrites text to remove the tell-tale patterns of AI writing. *Third-party (MIT), see credits* |

Install only some: `./install.sh humanizer watch`. Existing skills with the same name are backed up, never overwritten.

## Commands

| Command | What it does |
|---|---|
| [`/document-feature <name>`](commands/document-feature.md) | Finds every file behind a feature and writes two docs: one for developers, one for end users |

## Tools

| Tool | What it does | Stack |
|---|---|---|
| [`reading-room`](tools/reading-room) | Builds a library of 54 classics from Project Gutenberg, with one-sitting sections, a feed of passages that stand alone, a passage-a-day generator (text, Markdown, JSON, RSS) and a single-file reader | Python standard library |
| [`ical-day`](tools/ical-day) | Google Calendar / `.ics` to a clean per-day timeline in your time zone, with recurrence, exceptions and overnight events handled. CLI + serverless endpoint | Node + ical.js |
| [`video-depth`](tools/video-depth) | A local video becomes a depth-scan storyboard (one graded keyframe per scene) and an optional depth reel | Python + ffmpeg + [depth-ghost](https://github.com/Bazhart/depth-ghost) |

## Quick tour

```bash
# a passage a day, from a library you built yourself
cd tools/reading-room && python3 fetch.py && python3 library.py && python3 daily.py --markdown

# what does my week look like?
cd tools/ical-day && npm install && node cli.js "$GOOGLE_ICAL_URL" --days 7 --pretty

# storyboard a music video in depth (set up depth-ghost first, see tools/video-depth)
video-depth my_clip.mp4 --reel
```

## Sibling projects

| Repo | What |
|---|---|
| [song-dna](https://github.com/Bazhart/song-dna) | See who wrote, produced and sampled the song playing on Spotify, as a web app, Mac menu-bar app and iPhone widget |
| [tunerio](https://github.com/Bazhart/tunerio) | Key and BPM detector plugin (VST3 / AU / standalone) with live listening |
| [depth-ghost](https://github.com/Bazhart/depth-ghost) | Any photo or video becomes a glowing depth scan |

## The rest of the stack

Some skills I rely on aren't mine to redistribute. [STACK.md](STACK.md) lists them with where to get them.

## Credits and licenses

- Everything in this repo is MIT ([LICENSE](LICENSE)) **except** the third-party skills, which keep their own licenses:
  - `skills/humanizer`: © blader, MIT, from [blader/humanizer](https://github.com/blader/humanizer)
  - `skills/watch`: © Bradley Bonanno, MIT, from [bradautomates/claude-video](https://github.com/bradautomates/claude-video)
- Texts used by `reading-room` are public domain, via [Project Gutenberg](https://www.gutenberg.org).
