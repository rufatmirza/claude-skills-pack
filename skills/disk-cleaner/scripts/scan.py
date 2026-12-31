#!/usr/bin/env python3
"""Read-only disk scan for macOS. Deletes nothing.

Prints one markdown table of cleanup options, biggest first, plus the largest
files and folders to review. Usage:
    python3 scan.py            # full scan (1 to 3 minutes)
    python3 scan.py --quick    # known caches only, no home walk
    python3 scan.py --json     # machine-readable
"""
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import sim_wallpaper as wall
import worktrees as wt

sys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "..", "reel"))
try:
    import recordings as rec   # the reel skill's helper, if that skill is installed
except ImportError:
    rec = None

HOME = os.path.expanduser("~")
QUICK = "--quick" in sys.argv
AS_JSON = "--json" in sys.argv

# level: safe = rebuilds itself, nothing lost
#        check = probably fine, but look first
#        keep = only if you are sure (real data)
KNOWN = [
    # path, what, level, what you lose, how to clean
    ("~/Library/Developer/Xcode/DerivedData", "Xcode build cache", "safe", "next build is slower", "rm -rf ~/Library/Developer/Xcode/DerivedData/*"),
    ("~/Library/Developer/Xcode/iOS DeviceSupport", "Xcode iPhone symbols", "safe", "re-made when a phone connects", "rm -rf ~/Library/Developer/Xcode/iOS\\ DeviceSupport/*"),
    ("~/Library/Developer/Xcode/watchOS DeviceSupport", "Xcode watch symbols", "safe", "re-made when a watch connects", "rm -rf ~/Library/Developer/Xcode/watchOS\\ DeviceSupport/*"),
    ("~/Library/Developer/Xcode/Archives", "Xcode archives", "check", "crash symbols of shipped builds: keep the live versions", "delete old ones in Xcode > Organizer"),
    ("~/Library/Developer/CoreSimulator/Caches", "Simulator caches", "safe", "nothing", "rm -rf ~/Library/Developer/CoreSimulator/Caches/*"),
    ("~/Library/Caches/com.apple.dt.Xcode", "Xcode cache", "safe", "nothing", "rm -rf ~/Library/Caches/com.apple.dt.Xcode"),
    ("~/Library/Caches/Homebrew", "Homebrew downloads", "safe", "nothing", "brew cleanup --prune=all"),
    ("~/.npm/_cacache", "npm cache", "safe", "next install downloads again", "npm cache clean --force"),
    ("~/Library/pnpm/store", "pnpm store", "safe", "next install downloads again", "pnpm store prune"),
    ("~/Library/Caches/Yarn", "Yarn cache", "safe", "next install downloads again", "yarn cache clean"),
    ("~/Library/Caches/pip", "pip cache", "safe", "nothing", "pip3 cache purge"),
    ("~/.cache/uv", "uv cache", "safe", "next install downloads again", "uv cache clean (skip if uvx tools are running: it waits on their lock)"),
    ("~/.cache/pip", "pip cache", "safe", "nothing", "rm -rf ~/.cache/pip"),
    ("~/Library/Caches/ms-playwright", "Playwright browsers", "safe", "re-downloaded on next use", "rm -rf ~/Library/Caches/ms-playwright"),
    ("~/.gradle/caches", "Gradle cache", "safe", "next build downloads again", "rm -rf ~/.gradle/caches"),
    ("~/.m2/repository", "Maven cache", "safe", "next build downloads again", "rm -rf ~/.m2/repository"),
    ("~/.cargo/registry", "Rust crates cache", "safe", "next build downloads again", "rm -rf ~/.cargo/registry"),
    ("~/go/pkg/mod", "Go modules cache", "safe", "next build downloads again", "go clean -modcache"),
    ("~/.cache/huggingface", "Hugging Face models", "check", "models download again", "huggingface-cli delete-cache"),
    ("~/.ollama/models", "Ollama models", "check", "models download again", "ollama rm <model>"),
    ("~/Library/Containers/com.docker.docker", "Docker disk", "check", "unused images and volumes", "docker system prune -a"),
    ("~/Library/Application Support/MobileSync/Backup", "iPhone backups", "keep", "the backup itself", "Finder > iPhone > Manage Backups"),
    ("~/Library/Messages/Attachments", "Messages attachments", "keep", "photos and files in chats", "System Settings > General > Storage > Messages"),
    ("~/Library/Mail", "Mail", "keep", "local mail copies", "Mail settings, or leave"),
    ("~/.Trash", "Trash", "check", "files in Trash, for good", "empty Trash in Finder"),
    ("~/Library/Caches", "App caches (all)", "safe", "apps rebuild them; sign-ins stay", "see top folders below; quit the app first"),
]


def du_kb(path, timeout=180):
    """Size in KB, or None if missing/unreadable."""
    if not os.path.exists(path):
        return None
    try:
        out = subprocess.run(["du", "-sk", path], capture_output=True, text=True, timeout=timeout)
        line = out.stdout.strip().splitlines()
        return int(line[-1].split("\t")[0]) if line else None
    except (subprocess.TimeoutExpired, ValueError):
        return None


def human(kb):
    if kb is None:
        return "?"
    gb = kb / 1024 / 1024
    return f"{gb:.1f} GB" if gb >= 1 else f"{kb / 1024:.0f} MB"


def run(cmd, timeout=60):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout
    except Exception:
        return ""


def disk():
    total, used, free = shutil.disk_usage("/")
    return {"total_gb": round(total / 1e9), "free_gb": round(free / 1e9, 1), "used_pct": round(used / total * 100)}


def simulators():
    """Simulator devices, broken ones and unused runtimes."""
    rows = []
    raw = run(["xcrun", "simctl", "list", "devices", "-j"])
    if not raw:
        return rows
    data = json.loads(raw).get("devices", {})
    base = os.path.join(HOME, "Library/Developer/CoreSimulator/Devices")
    devs = [d for ds in data.values() for d in ds]
    unavailable = [d for d in devs if not d.get("isAvailable", True)]
    good = [d for d in devs if d.get("isAvailable", True)]
    pictures = {d["udid"]: wall.size_kb(d["udid"]) for d in good}
    if sum(pictures.values()) > 500 * 1024:
        rows.append(dict(what="Old wallpaper pictures in the simulators", path=base, kb=sum(pictures.values()), level="safe",
                         lose="nothing, apps on them stay; they come back slowly with use",
                         clean="python3 ~/.claude/skills/disk-cleaner/scripts/sim_wallpaper.py --clean"))
    with ThreadPoolExecutor(8) as ex:
        sizes = list(ex.map(lambda d: du_kb(os.path.join(base, d["udid"])), good))
    for d, kb in zip(good, sizes):
        kb = (kb or 0) - pictures[d["udid"]]   # counted in the row above
        if kb > 1024 * 1024:
            rows.append(dict(what=f"Simulator: {d['name']}", path=os.path.join(base, d["udid"]), kb=kb,
                             level="check", lose="apps and data installed on it",
                             clean=f"xcrun simctl erase {d['udid']} (keeps the device) or xcrun simctl delete {d['udid']}"))
    if unavailable:
        kb = sum(du_kb(os.path.join(base, d["udid"])) or 0 for d in unavailable)
        rows.append(dict(what=f"Broken simulators ({len(unavailable)})", path=base, kb=kb, level="safe",
                         lose="nothing, their runtime is gone", clean="xcrun simctl delete unavailable"))
    rt_raw = run(["xcrun", "simctl", "runtime", "list", "-j"])
    if rt_raw:
        try:
            rts = json.loads(rt_raw)
            used = {k for k, v in data.items() if v}
            for rid, rt in rts.items():
                ident = rt.get("runtimeIdentifier", "")
                if ident and ident not in used:
                    rows.append(dict(what=f"Unused simulator runtime {rt.get('version', '')} {rt.get('platformIdentifier', '').split('.')[-1]}",
                                     path=rt.get("path", ""), kb=int(rt.get("sizeBytes", 0) / 1024), level="safe",
                                     lose="that OS version for simulators", clean=f"xcrun simctl runtime delete {rid}"))
        except Exception:
            pass
    return rows


def snapshots():
    out = run(["tmutil", "listlocalsnapshots", "/"])
    snaps = [l for l in out.splitlines() if l.startswith("com.apple")]
    if not snaps:
        return []
    return [dict(what=f"Local snapshots ({len(snaps)})", path="/", kb=0, size="hidden", level="check",
                 lose="restore points; macOS frees them when space runs low",
                 clean="sudo tmutil thinlocalsnapshots / 999999999999 4 (you run it yourself)")]


def known():
    rows = []
    paths = [os.path.expanduser(k[0]) for k in KNOWN]
    with ThreadPoolExecutor(8) as ex:
        sizes = list(ex.map(du_kb, paths))
    for (p, what, level, lose, clean), path, kb in zip(KNOWN, paths, sizes):
        if kb and kb > 50 * 1024:
            rows.append(dict(what=what, path=path, kb=kb, level=level, lose=lose, clean=clean))
    return rows


def top_children(path, n=12, min_mb=300, skip=()):
    try:
        kids = [os.path.join(path, k) for k in os.listdir(path) if k not in skip]
    except OSError:
        return []
    kids = [k for k in kids if os.path.isdir(k) and not os.path.islink(k)]
    with ThreadPoolExecutor(8) as ex:
        sizes = list(ex.map(du_kb, kids))
    out = [(k, s) for k, s in zip(kids, sizes) if s and s > min_mb * 1024]
    return sorted(out, key=lambda x: -x[1])[:n]


def stale_node_modules(days=30):
    roots = wt.ROOTS
    found, cutoff = [], time.time() - days * 86400
    for root in roots:
        if not os.path.isdir(root):
            continue
        out = run(["find", root, "-maxdepth", "6", "-type", "d", "-name", "node_modules", "-prune"], timeout=120)
        for nm in out.splitlines():
            project = os.path.dirname(nm)
            try:
                if os.path.getmtime(project) < cutoff:
                    found.append(nm)
            except OSError:
                pass
    if not found:
        return []
    with ThreadPoolExecutor(8) as ex:
        sizes = list(ex.map(du_kb, found))
    total = sum(s or 0 for s in sizes)
    detail = sorted(zip(found, sizes), key=lambda x: -(x[1] or 0))[:10]
    return [dict(what=f"node_modules in {len(found)} projects idle {days}+ days", path=";".join(f for f, _ in detail),
                 kb=total, level="safe", lose="npm install brings them back",
                 clean="rm -rf <each path> (list in --json)")]


def worktree_rows():
    try:
        return wt.collect()
    except Exception as e:
        print(f"Worktrees could not be checked: {e}", file=sys.stderr)
        return []


def recording_rows():
    """Videos the reel skill saved. You empty that folder yourself, so this only says how big it is."""
    r = rec.report() if rec else {"count": 0}
    if not r["count"]:
        return []
    old = f", {rec.human(r['idle_bytes'])} not touched for {rec.IDLE_DAYS}+ days" if r["idle_count"] else ""
    return [dict(what=f"Videos saved by the reel skill ({r['count']} folders{old})", path=r["folder"], kb=r["bytes"] // 1024,
                 level="check", lose="the saved videos and stills",
                 clean=f"open {r['folder']} and move what you don't need to the Trash")]


def big_files(min_gb=1):
    out = run(["mdfind", "-onlyin", HOME, f"kMDItemFSSize > {min_gb * 1024 ** 3}"], timeout=60)
    files = []
    for f in out.splitlines():
        if "/Library/Developer/CoreSimulator/" in f or "/.Trash/" in f or f.startswith(os.path.join(HOME, "Downloads") + "/"):
            continue
        try:
            if os.path.isdir(f):
                continue
            st = os.stat(f)
            files.append((f, st.st_size // 1024, st.st_atime))
        except OSError:
            pass
    return sorted(files, key=lambda x: -x[1])[:15]


def main():
    t0 = time.time()
    d = disk()
    pool = ThreadPoolExecutor(1)
    pending = None if QUICK else pool.submit(worktree_rows)  # runs beside the rest
    rows = known() + simulators() + snapshots() + recording_rows()
    if not QUICK:
        rows += stale_node_modules()
    trees = pending.result() if pending else []
    rows.sort(key=lambda r: -r["kb"])
    caches = [] if QUICK else top_children(os.path.join(HOME, "Library/Caches"), 10, 300)
    home = [] if QUICK else top_children(HOME, 15, 1000, skip=("Library", "Downloads"))
    library = [] if QUICK else top_children(os.path.join(HOME, "Library"), 10, 1000)
    docs = [] if QUICK else sorted((c for r in wt.ROOTS for c in top_children(r, 12, 1000)), key=lambda x: -x[1])[:12]
    apps = [] if QUICK else top_children("/Applications", 10, 1000)
    appsup = [] if QUICK else top_children(os.path.join(HOME, "Library/Application Support"), 10, 1000)
    files = [] if QUICK else big_files()

    if AS_JSON:
        print(json.dumps(dict(disk=d, options=rows, caches=caches, home=home, app_support=appsup,
                              big_files=files, library=library, projects=docs, applications=apps, worktrees=trees), indent=1))
        return

    icon = {"safe": "🟢 safe", "check": "🟡 check", "keep": "🔴 keep"}
    print(f"**Disk:** {d['free_gb']} GB free of {d['total_gb']} GB ({d['used_pct']}% used)\n")
    print("| # | What | Size | Safe? | What you lose | Clean with |")
    print("|---|---|---|---|---|---|")
    for i, r in enumerate(rows, 1):
        print(f"| {i} | {r['what']} | {r.get('size') or human(r['kb'])} | {icon[r['level']]} | {r['lose']} | `{r['clean']}` |")
    safe = sum(r["kb"] for r in rows if r["level"] == "safe")
    check = sum(r["kb"] for r in rows if r["level"] == "check")
    print(f"\n**Safe to free now:** {human(safe)}. **More after a look:** {human(check)}.")
    if trees:
        print(f"\n**Worktrees** ({len(trees)}, {human(sum(w['kb'] for w in trees))}):\n\n" + wt.table(trees))
    if caches:
        print("\n**Biggest app caches** (~/Library/Caches): " + ", ".join(f"{os.path.basename(p)} {human(s)}" for p, s in caches))
    if home:
        print("\n**Biggest folders in home:** " + ", ".join(f"{os.path.basename(p)} {human(s)}" for p, s in home))
    if library:
        print("\n**Biggest in ~/Library:** " + ", ".join(f"{os.path.basename(p)} {human(s)}" for p, s in library))
    if docs:
        print("\n**Biggest projects:** " + ", ".join(f"{os.path.basename(p)} {human(s)}" for p, s in docs))
    if apps:
        print("\n**Biggest apps:** " + ", ".join(f"{os.path.basename(p)} {human(s)}" for p, s in apps))
    if appsup:
        print("\n**Biggest in Application Support:** " + ", ".join(f"{os.path.basename(p)} {human(s)}" for p, s in appsup))
    if files:
        print("\n**Files over 1 GB:**\n")
        print("| File | Size | Last opened |")
        print("|---|---|---|")
        for f, kb, at in files:
            print(f"| `{f.replace(HOME, '~')}` | {human(kb)} | {time.strftime('%Y-%m-%d', time.localtime(at))} |")
    print(f"\n_Scan took {time.time() - t0:.0f}s. Nothing was deleted._")


if __name__ == "__main__":
    main()
