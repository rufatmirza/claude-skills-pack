#!/usr/bin/env python3
"""
reel: turn an Instagram Reel (or any short video) into something Claude Code can read.

Claude Code can't play video, so this saves:
  video.mp4        the reel itself (720p max, with audio), or a link to the file you gave
  transcript.txt   what is said, transcribed locally with whisper (nothing leaves the Mac)
  transcript.srt   the same with timestamps
  frames/          stills from the video, named by second (t012s.jpg = 12 seconds in)
  overview.jpg     all stills in one grid image, for a quick look at the whole reel
  README.md        caption, author, duration, link, and an index of the above

Usage:
  reel <url> [<url> ...]          Instagram, TikTok, YouTube Shorts, anything yt-dlp knows
  reel <video-file> [...]         a screen recording or any local video
  reel --no-transcript <url>      skip whisper (faster, for reels with only music)

Settings (env):
  REEL_DIR       where to save, default ~/Movies/Reels (outside git, see recordings.py)
  REEL_BROWSER   browser to borrow Instagram cookies from when a reel needs login
                 (chrome, safari, firefox, arc, brave...). Default: chrome
  REEL_FRAMES    how many stills to aim for, default 24
  REEL_WHISPER   path to a whisper.cpp model, default ~/whisper-models/ggml-large-v3-turbo.bin
"""

import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import recordings
from recordings import slug

OUT_ROOT = recordings.ROOT
BROWSER = os.environ.get("REEL_BROWSER", "chrome")
TARGET_FRAMES = int(os.environ.get("REEL_FRAMES", "24"))
WHISPER_MODELS = [
    Path(os.environ.get("REEL_WHISPER", "~/whisper-models/ggml-large-v3-turbo.bin")).expanduser(),
]


def die(msg):
    print(f"✗ {msg}", file=sys.stderr)
    sys.exit(1)


def run(cmd, **kw):
    return subprocess.run(cmd, text=True, capture_output=True, stdin=subprocess.DEVNULL, **kw)


def need(tool, hint):
    if not shutil.which(tool):
        die(f"{tool} is not installed. Install it with: {hint}")


# --- 1. get the video ---------------------------------------------------------

def download(url, tmp):
    """Download with yt-dlp. Try without login first, then with browser cookies."""
    base = [
        "yt-dlp", "--no-playlist", "--no-progress", "--quiet", "--no-warnings",
        "-S", "res:720,vcodec:h264,acodec:aac",
        "-f", "bv*+ba/b",
        "--merge-output-format", "mp4",
        "--write-info-json",
        "-o", str(tmp / "video.%(ext)s"),
    ]
    attempts = [[], ["--cookies-from-browser", BROWSER]]
    err = ""
    for i, extra in enumerate(attempts):
        if i == 1:
            print(f"  needs login, retrying with your {BROWSER} cookies…")
        r = run(base + extra + [url])
        video = next(tmp.glob("video.mp4"), None) or next(
            (p for p in tmp.glob("video.*") if p.suffix not in (".json", ".part")), None)
        if r.returncode == 0 and video:
            info = {}
            info_file = next(tmp.glob("*.info.json"), None)
            if info_file:
                info = json.loads(info_file.read_text())
                info_file.unlink()
            return video, info
        err = (r.stderr or r.stdout).strip()
    die(f"Download failed.\n{err}\n\nIf it says login is required, log in to Instagram in "
        f"{BROWSER} (or set REEL_BROWSER to the browser where you are logged in).")


# --- 2. stills ------------------------------------------------------------------

def duration_of(video):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", str(video)])
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def extract_frames(video, out, duration):
    frames = out / "frames"
    if frames.exists():
        shutil.rmtree(frames)     # stills of an earlier run, cut again below
    frames.mkdir()
    # one still every `step` seconds, never closer than 1s, about TARGET_FRAMES total
    step = max(1, math.ceil(duration / TARGET_FRAMES)) if duration else 2
    tmp_pattern = frames / "f%04d.jpg"
    run(["ffmpeg", "-v", "error", "-y", "-i", str(video),
         "-vf", f"fps=1/{step},scale=-2:'min(720,ih)'",
         "-q:v", "4", str(tmp_pattern)])
    names = []
    for i, f in enumerate(sorted(frames.glob("f*.jpg"))):
        t = i * step
        new = frames / f"t{t:03d}s.jpg"
        f.rename(new)
        names.append(new.name)

    # overview grid: every still, small, in reading order (left to right, top to bottom)
    n = len(names)
    if n:
        cols = min(6, n)
        rows = math.ceil(n / cols)
        run(["ffmpeg", "-v", "error", "-y", "-i", str(video),
             "-vf", f"fps=1/{step},scale=200:-2,tile={cols}x{rows}:padding=4:color=white",
             "-frames:v", "1", "-q:v", "4", str(out / "overview.jpg")])
    return names, step


# --- 3. transcript --------------------------------------------------------------

def transcribe(video, out):
    if not shutil.which("whisper-cli"):
        print("  whisper-cli not found, skipping transcript (brew install whisper-cpp)")
        return None
    model = next((m for m in WHISPER_MODELS if m.exists()), None)
    if not model:
        print("  no whisper model found, skipping transcript (see Setup in SKILL.md)")
        return None
    wav = out / "audio.wav"
    r = run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000",
             "-c:a", "pcm_s16le", str(wav)])
    if r.returncode != 0 or not wav.exists():
        print("  this video has no audio track")
        return None
    # no -np here: it would also hide the "auto-detected language" line we read below
    r = run(["whisper-cli", "-m", str(model), "-l", "auto",
             "-otxt", "-osrt", "-of", str(out / "transcript"), str(wav)])
    wav.unlink(missing_ok=True)
    txt = out / "transcript.txt"
    if r.returncode != 0 or not txt.exists():
        print("  transcription failed:", (r.stderr or "").strip()[-300:])
        return None
    lang = re.search(r"auto-detected language: (\w+)", r.stderr or "")
    text = "\n".join(line.strip() for line in txt.read_text().splitlines() if line.strip())
    txt.write_text(text + "\n")
    return {"text": text, "lang": lang.group(1) if lang else "?"}


# --- 4. put it together ---------------------------------------------------------

def process(source, do_transcript):
    is_file = Path(source).expanduser().exists()
    print(f"\n▸ {source}")
    with tempfile.TemporaryDirectory(prefix="reel-") as t:
        tmp = Path(t)
        if is_file:
            src = Path(source).expanduser().resolve()
            info, name = {"title": src.stem}, src.stem
            # the file stays where it is and is linked: never a second copy, and never a wiped folder,
            # because this may be the only one
            out, final_video = recordings.take_in(src)
            print(f"  recording is at {final_video}")
        else:
            print("  downloading…")
            video, info = download(source, tmp)
            name = slug(info.get("id") or info.get("display_id") or "", "reel")
            out = OUT_ROOT / name
            out.mkdir(parents=True, exist_ok=True)
            final_video = out / "video.mp4"
            shutil.move(str(video), final_video)

    duration = duration_of(final_video)
    print(f"  saved video ({duration:.0f}s), extracting stills…")
    frames, step = extract_frames(final_video, out, duration)

    tr = None
    if do_transcript:
        print("  transcribing audio (local whisper)…")
        tr = transcribe(final_video, out)

    caption = (info.get("description") or "").strip()
    author = info.get("uploader") or info.get("channel") or info.get("uploader_id") or ""
    link = info.get("webpage_url") or ("" if is_file else source)

    lines = [f"# {info.get('title') or name}", ""]
    if author:
        lines.append(f"- Author: {author}")
    if link:
        lines.append(f"- Link: {link}")
    lines.append(f"- Duration: {duration:.0f}s")
    if info.get("like_count") is not None:
        lines.append(f"- Likes: {info['like_count']}")
    lines += ["", "## Caption", "", caption or "(none)", "", "## Transcript", ""]
    if tr:
        lines.append(f"Language: {tr['lang']}. Timestamps in transcript.srt.")
        lines += ["", tr["text"] or "(no speech detected)"]
    else:
        lines.append("(not transcribed)")
    lines += ["", "## Files", "",
              f"- {final_video.name}: the {'recording' if is_file else 'reel'}",
              f"- overview.jpg: all {len(frames)} stills in one grid, left to right, top to bottom, one every {step}s",
              f"- frames/: the same stills at full size, file name = second in the video ({', '.join(frames[:3])}{'…' if len(frames) > 3 else ''})"]
    if tr:
        lines += ["- transcript.txt / transcript.srt: speech, plain and timed"]
    (out / "README.md").write_text("\n".join(lines) + "\n")

    print(f"  ✓ done: {out}")
    print(f"    {len(frames)} stills (every {step}s), transcript: "
          f"{'yes, ' + tr['lang'] if tr else 'no'}")
    return out


def main():
    args = sys.argv[1:]
    if not args or args[0] in ("-h", "--help"):
        print(__doc__.strip())
        sys.exit(0 if args else 1)
    do_transcript = True
    if "--no-transcript" in args:
        do_transcript = False
        args = [a for a in args if a != "--no-transcript"]
    need("ffmpeg", "brew install ffmpeg")
    if any(not Path(a).expanduser().exists() for a in args):
        need("yt-dlp", "brew install yt-dlp")

    outs = [process(a, do_transcript) for a in args]
    print("\nRead next:")
    for o in outs:
        print(f"  {o}/README.md")
        print(f"  {o}/overview.jpg")
    print("\n" + recordings.line())


if __name__ == "__main__":
    main()
