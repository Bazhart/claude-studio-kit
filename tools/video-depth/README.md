# video-depth

**Drop in a video, get a depth-scan storyboard**: one keyframe per scene, each graded into the glowing [depth-ghost](https://github.com/Bazhart/depth-ghost) look and laid out next to the original. Add `--reel` for a cut-down depth reel with the original audio.

![A contact sheet: three scenes, source and depth side by side](docs/contact_sheet.jpg)

<sub>Contact sheet from a synthetic three-shot test clip.</sub>

It joins ffmpeg scene detection with depth-ghost's depth grading. Useful for music-video treatments, mood boards and pitching a visual idea before you shoot.

**Local files only.** It never downloads video. Use footage you own or have permission to use.

## Setup

video-depth drives [depth-ghost](https://github.com/Bazhart/depth-ghost), so set that up first. Pick one route. You also need ffmpeg (`brew install ffmpeg`).

**A. You use depth-ghost as a Claude Code skill**: its `install.sh` already set everything up.

```bash
git clone https://github.com/Bazhart/depth-ghost.git && bash depth-ghost/install.sh   # skip if already done
alias video-depth="$HOME/.depth-ghost/.venv/bin/python $PWD/claude-studio-kit/tools/video-depth/video_depth.py"
```

The script finds `~/.claude/skills/depth-ghost/scripts/depth_ghost.py` on its own. The alias runs it with the Python environment that `install.sh` created.

**B. Standalone**: no Claude Code skill, just a virtual environment.

```bash
git clone https://github.com/Bazhart/depth-ghost.git
python3 -m venv .venv && source .venv/bin/activate          # needs Python 3.10–3.12, e.g. python3.12 -m venv .venv
pip install -r depth-ghost/skill/depth-ghost/scripts/requirements.txt
export DEPTH_GHOST="$PWD/depth-ghost/skill/depth-ghost/scripts/depth_ghost.py"
alias video-depth="python $PWD/claude-studio-kit/tools/video-depth/video_depth.py"
```

If depth-ghost is cloned next to `claude-studio-kit` (or in the folder you run from), `DEPTH_GHOST` is optional: the script looks for `depth-ghost/skill/depth-ghost/scripts/depth_ghost.py` nearby.

## Use

```bash
video-depth my_clip.mp4                                  # storyboard
video-depth my_clip.mp4 --reel --clip-seconds 1.5        # + depth reel
video-depth my_clip.mp4 --threshold 0.2 --max-scenes 20  # more sensitive cut detection
video-depth my_clip.mp4 -- --gamma 2.4 --lift 0.4        # anything after -- goes to depth-ghost
```

Output in `video-depth-out/<name>/`:

| File | What |
|---|---|
| `contact_sheet.jpg` | source and depth side by side, one row per scene, with timestamps |
| `keyframes/` | the scene frames and their `_depth.png` versions |
| `depth_reel.mp4` | with `--reel`: a short depth clip from every scene, original audio |
| `manifest.json` | scene times and file paths, for scripting |

Speed: the first run downloads the depth model. Keyframes use depth-ghost's image model (`large` by default; pass `-- --model small --no-tta` for speed). The reel uses `small` unless you pass `--model` yourself.
