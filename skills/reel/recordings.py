#!/usr/bin/env python3
"""
The one folder for videos you asked Claude to watch: ~/Movies/Reels.

It is outside every project, so nothing in it can reach GitHub. Downloaded videos and the stills cut from
them live here. A video that is already on your disk stays where it is and is only linked. Nothing here is
ever deleted by a tool: this tells how big it is and what has not been used for a while, you empty it yourself.

  recordings.py                 how big the folder is and what could go to the Trash (changes nothing)
  recordings.py --json          the same, for other tools
  recordings.py --add <file>    link a video in, without watching it

Used by reel.py and by disk-cleaner's scan.py.
Settings (env): REEL_DIR, another folder instead of ~/Movies/Reels.
"""
import filecmp
import json
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(os.environ.get("REEL_DIR", "~/Movies/Reels")).expanduser()
IDLE_DAYS = 14


def slug(text, fallback="video"):
    s = re.sub(r"[^A-Za-z0-9_-]+", "-", text).strip("-")
    return s[:60] or fallback


def inside(path, folder):
    try:
        Path(path).resolve().relative_to(Path(folder).resolve())
        return True
    except ValueError:
        return False


def may_move(src):
    """Only a video dropped loose into the recordings folder itself is moved. Any other file is linked."""
    return Path(src).resolve().parent == ROOT.resolve()


def same(a, b):
    a, b = Path(a), Path(b)
    return a.is_file() and b.is_file() and (
        os.path.samefile(a, b) or (a.stat().st_size == b.stat().st_size and filecmp.cmp(a, b, shallow=False)))


def place(src, dst):
    """Put src at dst without ever making a second copy and without ever overwriting another file."""
    src, dst = Path(src).resolve(), Path(dst)
    if dst.exists() or dst.is_symlink():
        if dst.exists() and same(src, dst):
            if not dst.is_symlink() and not os.path.samefile(src, dst) and may_move(src):
                os.replace(src, dst)      # the same video twice: one stays
            return dst
        raise FileExistsError("%s is already there and is a different file" % dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    if may_move(src):
        if src.stat().st_dev != dst.parent.stat().st_dev:
            raise OSError("%s is on another disk, move it by hand" % src)
        os.rename(src, dst)
    else:
        dst.symlink_to(src)
    return dst


def folder_for(src):
    """The folder of one recording. A different recording with the same name gets -2, -3 ..."""
    src = Path(src).resolve()
    base, n = slug(src.stem), 1
    while True:
        out = ROOT / (base if n == 1 else "%s-%d" % (base, n))
        video = out / ("video" + src.suffix.lower())
        if not out.exists() or same(src, video):
            return out, video
        n += 1


def take_in(src):
    """Returns (folder, video) in the recordings folder for a file on this disk."""
    src = Path(src).expanduser().resolve()
    if inside(src, ROOT) and src.parent != ROOT.resolve():
        return src.parent, src            # already here: work in place
    out, video = folder_for(src)
    return out, place(src, video)


# --- how big, and what could go --------------------------------------------------

def measure(folder):
    size, newest = 0, 0.0
    walk = os.walk(folder) if folder.is_dir() else [(str(folder.parent), [], [folder.name])]
    for r, _, files in walk:
        for name in files:
            if name == ".DS_Store":
                continue
            st = os.lstat(os.path.join(r, name))
            size += st.st_blocks * 512
            newest = max(newest, st.st_mtime)
    return size, newest or folder.stat().st_mtime


def report():
    rows = []
    if ROOT.is_dir():
        for p in sorted(ROOT.iterdir()):
            if p.name.startswith("."):
                continue
            size, newest = measure(p)
            rows.append({"name": p.name, "bytes": size, "idle_days": int((time.time() - newest) // 86400)})
    rows.sort(key=lambda r: -r["bytes"])
    idle = [r for r in rows if r["idle_days"] >= IDLE_DAYS]
    return {"folder": str(ROOT), "count": len(rows), "bytes": sum(r["bytes"] for r in rows),
            "idle_count": len(idle), "idle_bytes": sum(r["bytes"] for r in idle), "rows": rows}


def human(n):
    return "%.1f GB" % (n / 1e9) if n >= 1e9 else "%d MB" % round(n / 1e6)


def line(r=None):
    r = r or report()
    if not r["count"]:
        return "Recordings folder is empty."
    text = "Recordings folder: %s in %d folders." % (human(r["bytes"]), r["count"])
    if r["idle_count"]:
        text += " %s of it (%d) not touched for %d+ days, can go to the Trash." % (human(r["idle_bytes"]), r["idle_count"], IDLE_DAYS)
    return text


def main():
    args = sys.argv[1:]
    if args and args[0] in ("-h", "--help"):
        print(__doc__.strip())
    elif args and args[0] == "--add":
        for a in args[1:]:
            if not Path(a).expanduser().is_file():
                sys.exit("not a file: %s" % a)
            print("%s -> %s" % (a, take_in(a)[1]))
    elif args == ["--json"]:
        print(json.dumps(report(), ensure_ascii=False, indent=1))
    elif not args:
        r = report()
        print(line(r))
        print(r["folder"])
        for x in r["rows"][:10]:
            print("  %8s  %3d days  %s" % (human(x["bytes"]), x["idle_days"], x["name"]))
    else:
        sys.exit("unknown option, see --help")


if __name__ == "__main__":
    main()
