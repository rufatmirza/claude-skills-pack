#!/usr/bin/env python3
"""Old wallpaper pictures inside the iOS simulators.

iOS simulators write new wallpaper pictures as they are used (0.2 to 0.6 GB at a time,
seemingly at every start) and never remove the old ones. Deleting them is safe:
the simulator makes new ones, and the apps and their data stay.

    python3 sim_wallpaper.py                  # list, read-only
    python3 sim_wallpaper.py --clean          # clean the ones that are switched off
    python3 sim_wallpaper.py --clean --wait   # also wait for the ones in use, then shut down and clean
    add a UDID to do only that one

Never stops a test. A simulator that is on is skipped, or with --wait cleaned
after 5 minutes in which nothing used it. It stays switched off afterwards.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time

BASE = os.path.expanduser("~/Library/Developer/CoreSimulator/Devices")
STORE = "data/Library/Application Support/PRBPosterExtensionDataStore"
SCRIPT = re.compile(r"(/[^\s'\";|&()]+\.(?:sh|py|mjs|zsh))")


def store(udid):
    return os.path.join(BASE, udid, STORE)


def size_kb(udid):
    if not os.path.isdir(store(udid)):
        return 0
    out = subprocess.run(["du", "-sk", store(udid)], capture_output=True, text=True).stdout.split()
    return int(out[0]) if out else 0


def devices():
    raw = subprocess.run(["xcrun", "simctl", "list", "devices", "-j"], capture_output=True, text=True, timeout=60).stdout
    return {d["udid"]: d for devs in json.loads(raw)["devices"].values() for d in devs}


def names_it(path, udid, depth=2):
    """Does this script, or a script it calls, name the simulator?"""
    try:
        if os.path.getsize(path) > 500_000:
            return False
        text = open(path, errors="ignore").read()
    except OSError:
        return False
    return udid in text or (depth > 0 and any(names_it(p, udid, depth - 1) for p in set(SCRIPT.findall(text)) if p != path))


def used_by(udid):
    """What is using the simulator right now, or None."""
    out = subprocess.run(["ps", "-axww", "-o", "pid=,command="], capture_output=True, text=True, errors="ignore").stdout
    for line in out.splitlines():
        pid, _, cmd = line.strip().partition(" ")
        if "sim_wallpaper.py" in cmd or int(pid) == os.getpid():
            continue
        if udid in cmd and re.search(r"/xcodebuild |/xctest |-Runner|simctl ", cmd):
            return "a test is running on it"
        m = re.match(r"(?:\S*/)?(?:zsh|bash|sh|python3?|node)\s+(/\S+\.(?:sh|py|mjs|zsh))", cmd)
        if m and names_it(m.group(1), udid):
            return "a script is waiting for it"
    return None


def clean(udid, d, wait):
    if not size_kb(udid):
        return "nothing to clean"
    calm = 0
    while True:
        why, on = used_by(udid), devices()[udid]["state"] != "Shutdown"
        if not why and not on:
            break
        if not wait:
            return f"skipped, {why or 'it is switched on'}"
        calm = 0 if why else calm + 1
        if calm > 10:
            subprocess.run(["xcrun", "simctl", "shutdown", udid], capture_output=True, timeout=120)
            time.sleep(5)
            if devices()[udid]["state"] != "Shutdown":
                return "did not shut down, nothing deleted"
            break
        time.sleep(30)
    kb, old = size_kb(udid), store(udid) + f".old-{os.getpid()}"
    os.rename(store(udid), old)      # quick, so a start in the middle finds no half-deleted folder
    shutil.rmtree(old)
    return f"cleaned, {kb / 1048576:.1f} GB freed"


if __name__ == "__main__":
    args = sys.argv[1:]
    if set(a for a in args if a.startswith("-")) - {"--clean", "--wait"}:
        sys.exit(__doc__)
    pick = [a for a in args if not a.startswith("-")]
    devs = devices()
    if set(pick) - set(devs):
        sys.exit("No simulator with this UDID: " + ", ".join(sorted(set(pick) - set(devs))))
    for u in pick or sorted(devs):
        if not size_kb(u):
            continue
        d = devs[u]
        if "--clean" in args:
            print(f"{d['name']}: {clean(u, d, '--wait' in args)}", flush=True)
        else:
            state = used_by(u) or ("switched off" if d["state"] == "Shutdown" else "switched on")
            print(f"{d['name']}: {size_kb(u) / 1048576:.1f} GB, {state}  ({u})")
