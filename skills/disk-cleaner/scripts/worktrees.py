#!/usr/bin/env python3
"""Git worktrees: list them with size and state. Read-only, it changes nothing.

    python3 worktrees.py          # table of the ones worth a look
    python3 worktrees.py --all    # every worktree
"""
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

# Where projects usually live. Add your own folder here if it is somewhere else.
ROOTS = [os.path.join(os.path.expanduser("~"), r) for r in
         ("Documents/Projects", "Documents/GitHub", "Projects", "Developer", "code", "dev", "src", "repos", "git", "work")]
BUSY_HOURS = 12
IDLE_DAYS = 7


def run(cmd, cwd=None, timeout=120):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, errors="surrogateescape", timeout=timeout)
    return r.returncode, r.stdout, r.stderr


def git(path, *args):
    code, out, err = run(["git", *args], cwd=path)
    if code:
        raise RuntimeError(err.strip() or f"git {args[0]} failed")
    return out


def projects():
    roots = [r for r in ROOTS if os.path.isdir(r)]
    if not roots:
        return []
    out = run(["find", *roots, "-maxdepth", "4", "-name", "node_modules", "-prune", "-o", "-name", ".git", "-type", "d", "-print"])[1]
    found = {os.path.realpath(os.path.dirname(g)) for g in out.splitlines() if os.path.isdir(os.path.join(g, "worktrees"))}
    return sorted(found)


def linked(project):
    paths = [l[9:] for l in git(project, "worktree", "list", "--porcelain").splitlines() if l.startswith("worktree ")]
    return [p for p in paths[1:] if os.path.isdir(p)]


def open_paths():
    code, out, _ = run(["lsof", "-u", str(os.getuid()), "-Fn"])
    if not out:
        raise RuntimeError("lsof gave nothing, so worktrees in use cannot be told apart")
    return [l[1:] for l in out.splitlines() if l.startswith("n/")]


def last_edit(path):
    newest = 0
    for f in git(path, "ls-files", "-z", "-c", "-o", "--exclude-standard").split("\0"):
        try:
            newest = max(newest, os.lstat(os.path.join(path, f)).st_mtime) if f else newest
        except OSError:
            pass
    return newest


def inspect(project, path, opened):
    w = dict(project=project, path=path, name=os.path.basename(path), kb=0)
    try:
        w["kb"] = int(run(["du", "-sk", path])[1].split("\t")[0])
        w["unsaved"] = len(git(path, "status", "--porcelain").splitlines())
        w["branch"] = git(path, "branch", "--show-current").strip()
        w["days"] = (time.time() - last_edit(path)) / 86400
        gitdir = git(path, "rev-parse", "--absolute-git-dir").strip()
        real = os.path.realpath(path)
        if any(o == real or o.startswith(real + "/") for o in opened):
            w["state"] = "in use"
        elif w["days"] * 24 < BUSY_HOURS or os.path.exists(os.path.join(gitdir, "index.lock")):
            w["state"] = "edited today"
        else:
            w["state"] = "not in use"
        w["idle"] = w["state"] == "not in use" and not w["unsaved"] and bool(w["branch"]) and w["days"] >= IDLE_DAYS
    except Exception as e:
        w.update(state=f"could not check: {e}"[:80], idle=False)
    return w


def collect():
    opened = open_paths()
    jobs = [(p, t, opened) for p in projects() for t in linked(p)]
    with ThreadPoolExecutor(6) as ex:
        return sorted(ex.map(lambda j: inspect(*j), jobs), key=lambda w: -w["kb"])


def size(kb):
    return f"{kb / 1048576:.1f} GB" if kb >= 1048576 else f"{kb / 1024:.0f} MB"


def table(ws, everything=False):
    shown = [w for w in ws if everything or (w["idle"] and w["kb"] >= 50 * 1024) or w["kb"] >= 2 * 1048576
             or w["state"].startswith("could not")]
    lines = ["| Project | Worktree | Size | Last edit | Unsaved | State |", "|---|---|---|---|---|---|"]
    for w in shown:
        days = w.get("days")
        edit = "?" if days is None else "today" if days < 1 else "1 day ago" if days < 1.5 else f"{days:.0f} days ago"
        state = w["state"] + (", idle: could be removed" if w["idle"] else "")
        lines.append(f"| {os.path.basename(w['project'])} | `{w['name']}` | {size(w['kb'])} | {edit} | {w.get('unsaved', '?')} | {state} |")
    rest = [w for w in ws if w not in shown]
    if rest:
        lines.append(f"\n_{len(rest)} more ({size(sum(w['kb'] for w in rest))}) have little to free. All: worktrees.py --all_")
    return "\n".join(lines)


def main():
    args = sys.argv[1:]
    if args not in ([], ["--all"]):
        sys.exit(__doc__)
    print(table(collect(), bool(args)))


if __name__ == "__main__":
    main()
