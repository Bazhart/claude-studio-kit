# video-depth

**Drop in a video, get a depth-scan storyboard**: one keyframe per scene, each graded into the glowing [depth-ghost](https://github.com/Bazhart/depth-ghost) look and laid out next to the original. Add `--reel` for a cut-down depth reel with the original audio.

![A contact sheet: three scenes, source and depth side by side](docs/contact_sheet.jpg)

<sub>Contact sheet from a synthetic three-shot test clip.</sub>

It joins ffmpeg scene detection with depth-ghost's depth grading. Useful for music-video treatments, mood boards and pitching a visual idea before you shoot.

**Local files only.** It never downloads video. Use footage you own or have permission to use.

## Setup

```bash
git clone https://github.com/Bazhart/depth-ghost.git
cd depth-ghost && python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt
brew install ffmpeg
export DEPTH_GHOST="$PWD/depth_ghost.py"
```

## Use

```bash
python video_depth.py my_clip.mp4                                  # storyboard
python video_depth.py my_clip.mp4 --reel --clip-seconds 1.5        # + depth reel
python video_depth.py my_clip.mp4 --threshold 0.2 --max-scenes 20  # more sensitive cut detection
python video_depth.py my_clip.mp4 -- --gamma 2.4 --lift 0.4        # anything after -- goes to depth-ghost
```

Output in `video-depth-out/<name>/`:

| File | What |
|---|---|
| `contact_sheet.jpg` | source and depth side by side, one row per scene, with timestamps |
| `keyframes/` | the scene frames and their `_depth.png` versions |
| `depth_reel.mp4` | with `--reel`: a short depth clip from every scene, original audio |
| `manifest.json` | scene times and file paths, for scripting |

Speed: the first run downloads the depth model. Keyframes use depth-ghost's image model (`large` by default; pass `-- --model small --no-tta` for speed). The reel always uses `small`.
