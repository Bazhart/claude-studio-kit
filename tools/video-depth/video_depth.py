#!/usr/bin/env python3
"""video-depth: turn a local video into a depth-scan storyboard and reel.

  1. Find the scene changes          (ffmpeg scene detection)
  2. Pull one keyframe per scene     (ffmpeg)
  3. Grade every keyframe in depth   (depth-ghost: Depth Anything V2 + the "ghost" falloff)
  4. Build a contact sheet           source | depth, one row per scene
  5. Optional --reel                 a short depth clip from every scene, cut together with the original audio

Local files only: it never downloads anything except the depth model weights.
Use footage you own or have permission to use.

    python video_depth.py clip.mp4
    python video_depth.py clip.mp4 --reel --clip-seconds 1.5 --max-scenes 12
    python video_depth.py clip.mp4 --threshold 0.2 -- --gamma 2.4 --lift 0.4   # flags after -- go to depth-ghost

Needs: ffmpeg, and depth-ghost (https://github.com/Bazhart/depth-ghost) with its requirements.
depth_ghost.py is found automatically if you ran depth-ghost's install.sh
(~/.claude/skills/depth-ghost/scripts/depth_ghost.py) or cloned it next to this kit;
otherwise pass --depth-ghost PATH or set DEPTH_GHOST. Run this script with a Python that
has depth-ghost's requirements (after install.sh: ~/.depth-ghost/.venv/bin/python).
"""
from __future__ import annotations

import argparse, json, os, re, shutil, subprocess, sys
from pathlib import Path

VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".mkv", ".webm", ".avi"}


def log(msg: str) -> None:
    print(f"[video-depth] {msg}", flush=True)


def die(msg: str) -> None:
    sys.exit(f"[video-depth] error: {msg}")


def find_depth_ghost(explicit: str | None) -> Path:
    here = Path(__file__).resolve()
    in_repo = Path("skill/depth-ghost/scripts/depth_ghost.py")  # layout of github.com/Bazhart/depth-ghost
    candidates = [explicit, os.environ.get("DEPTH_GHOST"),
                  str(Path.home() / ".claude/skills/depth-ghost/scripts/depth_ghost.py"),  # after its install.sh
                  *(str(p / "depth-ghost" / in_repo) for p in [Path.cwd(), *here.parents])]  # a clone nearby
    for c in candidates:
        if c and Path(c).is_file():
            return Path(c)
    die("can't find depth_ghost.py. Run depth-ghost's install.sh, or clone https://github.com/Bazhart/depth-ghost "
        "and pass --depth-ghost /path/to/depth-ghost/skill/depth-ghost/scripts/depth_ghost.py (or set DEPTH_GHOST).")


def duration_of(video: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        die(f"ffprobe couldn't read {video.name}. Is it a video file?")


def scene_times(video: Path, threshold: float, max_scenes: int, duration: float) -> list[float]:
    log(f"finding scene changes (threshold {threshold}) ...")
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(video), "-vf", f"select='gt(scene,{threshold})',showinfo",
                        "-f", "null", "-"], capture_output=True, text=True)
    times = [0.0] + [float(t) for t in re.findall(r"pts_time:([\d.]+)", r.stderr)]
    if len(times) < 3 and duration > 0:  # few cuts: sample evenly instead
        n = max(3, min(max_scenes, int(duration // 2) or 3))
        times = [duration * (i + 0.5) / n for i in range(n)]
        log(f"few scene changes; sampling {n} evenly spaced frames instead")
    times = sorted({round(t, 2) for t in times if t < max(duration - 0.05, 0.01)})
    if len(times) > max_scenes:
        step = len(times) / max_scenes
        times = [times[int(i * step)] for i in range(max_scenes)]
    return times


def grab_frame(video: Path, t: float, dst: Path) -> None:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", str(video), "-frames:v", "1",
                    "-q:v", "2", "-vf", "scale='min(1280,iw)':-2", str(dst)], check=True)


def depth(py: str, dg: Path, target: Path, extra: list[str]) -> None:
    cmd = [py, str(dg), str(target), *extra]
    log("depth-ghost: " + " ".join(cmd[1:]))
    r = subprocess.run(cmd)
    if r.returncode:
        die("depth-ghost failed (see its output above)")


def contact_sheet(pairs: list[tuple[Path, Path, float]], dst: Path, width: int = 960) -> None:
    import cv2, numpy as np
    half, rows = width // 2, []
    for src, dep, t in pairs:
        a, b = cv2.imread(str(src)), cv2.imread(str(dep))
        h = int(a.shape[0] * half / a.shape[1])
        a, b = cv2.resize(a, (half, h)), cv2.resize(b, (half, h))
        row = np.hstack([a, b])
        cv2.putText(row, f"{int(t // 60):02d}:{t % 60:05.2f}", (12, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2, cv2.LINE_AA)
        rows.append(row)
        rows.append(np.full((6, width, 3), 12, np.uint8))
    cv2.imwrite(str(dst), np.vstack(rows[:-1]), [cv2.IMWRITE_JPEG_QUALITY, 90])


def make_reel(py: str, dg: Path, video: Path, times: list[float], seconds: float, work: Path, dst: Path,
              extra: list[str]) -> None:
    clips = []
    for i, t in enumerate(times):
        clip = work / f"scene_{i:03d}.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", str(video), "-t", f"{seconds}",
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "aac", "-ar", "48000", str(clip)], check=True)
        depth(py, dg, clip, extra if "--model" in extra else ["--model", "small", *extra])
        clips.append(clip.with_name(clip.stem + "_depth.mp4"))
    listing = work / "concat.txt"
    listing.write_text("".join(f"file '{c.resolve()}'\n" for c in clips))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", str(dst)], check=True)


def main() -> None:
    argv = sys.argv[1:]
    extra = argv[argv.index("--") + 1:] if "--" in argv else []
    argv = argv[:argv.index("--")] if "--" in argv else argv
    ap = argparse.ArgumentParser(description="Local video -> depth-scan storyboard (and optional reel).")
    ap.add_argument("video", help="a local video file")
    ap.add_argument("--out", help="output folder (default: ./video-depth-out/<name>)")
    ap.add_argument("--threshold", type=float, default=0.3, help="scene-change sensitivity 0-1; lower finds more cuts (0.3)")
    ap.add_argument("--max-scenes", type=int, default=12)
    ap.add_argument("--reel", action="store_true", help="also render a depth reel: a short clip from every scene")
    ap.add_argument("--clip-seconds", type=float, default=1.5, help="length of each reel clip (1.5)")
    ap.add_argument("--depth-ghost", help="path to depth_ghost.py")
    ap.add_argument("--python", default=sys.executable, help="Python that has depth-ghost's requirements (default: this one)")
    a = ap.parse_args(argv)

    if re.match(r"^[a-z]+://", a.video):
        die("local files only: this tool never downloads video. Pass a file you have the rights to use.")
    video = Path(a.video).expanduser().resolve()
    if not video.is_file() or video.suffix.lower() not in VIDEO_EXTS:
        die(f"not a video file: {a.video}")
    for b in ("ffmpeg", "ffprobe"):
        if not shutil.which(b):
            die(f"{b} not found (brew install ffmpeg)")
    dg = find_depth_ghost(a.depth_ghost)

    out = Path(a.out) if a.out else Path("video-depth-out") / video.stem
    frames_dir, work = out / "keyframes", out / "work"
    for d in (frames_dir, work):
        d.mkdir(parents=True, exist_ok=True)

    dur = duration_of(video)
    times = scene_times(video, a.threshold, a.max_scenes, dur)
    log(f"{len(times)} scenes in {dur:.1f}s")
    frames = []
    for i, t in enumerate(times):
        f = frames_dir / f"scene_{i:03d}.jpg"
        grab_frame(video, t, f)
        frames.append((f, t))

    depth(a.python, dg, frames_dir, extra)
    pairs = [(f, f.with_name(f.stem + "_depth.png"), t) for f, t in frames]
    missing = [p for _, p, _ in pairs if not p.exists()]
    if missing:
        die(f"depth-ghost produced no output for {len(missing)} frame(s)")

    sheet = out / "contact_sheet.jpg"
    contact_sheet(pairs, sheet)
    log(f"contact sheet -> {sheet}")

    reel = None
    if a.reel:
        reel = out / "depth_reel.mp4"
        make_reel(a.python, dg, video, times, a.clip_seconds, work, reel, extra)
        log(f"reel -> {reel}")

    manifest = {"video": video.name, "duration": round(dur, 2), "scenes": [
        {"t": t, "frame": str(f.relative_to(out)), "depth": str(p.relative_to(out))} for f, p, t in pairs],
        "contact_sheet": sheet.name, "reel": reel.name if reel else None, "depth_ghost_flags": extra}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1))
    log(f"done -> {out}")


if __name__ == "__main__":
    main()
