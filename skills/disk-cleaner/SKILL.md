---
name: disk-cleaner
description: Find where the Mac's disk space went and free it safely. Scans read-only (Xcode, simulators, package caches, app caches, Trash, old node_modules, git worktrees, files over 1 GB, biggest folders), shows one table of what to clean with size, how safe it is and what you lose, then cleans only the rows the user picks. Use when the user says /disk-cleaner, "clean my disk", "free up space", "disk is full", "low on storage", "what is taking space", "where did my space go", "find big files", or a build or simulator fails with "No space left on device". macOS only.
---

# Disk cleaner

Scan first, show one table, clean only what the user picks. Nothing is deleted without a yes.

## 1. Scan (read-only)

```bash
python3 ~/.claude/skills/disk-cleaner/scripts/scan.py          # full, 1 to 3 min, run in background; includes worktrees
python3 ~/.claude/skills/disk-cleaner/scripts/scan.py --quick  # known caches only, faster
python3 ~/.claude/skills/disk-cleaner/scripts/scan.py --json   # full paths, e.g. every node_modules
```

The script prints free space, one table of options (biggest first, 🟢 safe / 🟡 check / 🔴 keep), the worktrees worth a look, the biggest app caches, the biggest folders in home and Application Support, and files over 1 GB.

It looks for projects in the usual folders (`~/Documents/Projects`, `~/Projects`, `~/code`, `~/dev` and a few more). If the user keeps them elsewhere, add that folder to `ROOTS` in `scripts/worktrees.py`.

If a big folder in the summary is not in the table (a project's `out/`, renders, videos, `.venv`), look one level into it with `du -sk <dir>/* | sort -rn | head` and add it as a row with a clear level.

## 2. Show the result

Few words, the answer first:

- One line: free now, and how much the 🟢 rows would free.
- The table as the script printed it, plus any rows you added. Drop rows under 200 MB.
- Worktrees: at most the 8 biggest rows, and one line for the rest.
- Ask with the option picker (multi-select) which rows to clean. Recommend all 🟢 rows as the first option.

## 3. Clean what was picked

- Use each row's "Clean with" command. Prefer the tool's own command (`brew cleanup`, `npm cache clean`, `xcrun simctl delete`) over `rm`.
- **The user's own files** (big files, project outputs): move to Trash (`mv <file> ~/.Trash/`), never `rm`. Emptying Trash is permanent: ask once more, naming the size, and say it cannot be undone.
- **Downloads** is left out of the scan on purpose, because people keep real files there. Look into it only if the user asks.
- **Running apps:** quit an app before clearing its cache. Check with `pgrep -x <App>`; if it runs, skip that cache and say so. `uv cache clean` hangs while `uvx` tools run: skip it then.
- **Never touch** unless the user names them: project source, `~/.claude`, shell settings like `~/.zshrc`, the Photos library, iPhone backups and Mail.
- **Simulators:** `erase` keeps the device and empties it, `delete` removes it. Both lose the apps and data on it, so say which one you will run.
- **Old wallpaper pictures in the simulators:** `scripts/sim_wallpaper.py --clean`. It skips a simulator that is on. With `--wait` it waits for 5 quiet minutes, shuts the simulator down and cleans it. The pictures come back slowly with use.
- Commands that need `sudo` (local snapshots): give the user the exact command to run.

## Worktrees

Extra project copies that coding sessions leave behind.

- **idle: could be removed:** nothing unsaved and no edits for 7+ days. Treat it as a 🟡 row and never recommend it by default. First show the files git ignores there (`git status --ignored --short`), because they are lost for good. Then `git worktree remove <path>`, never `--force`. The branch stays.
- **in use** or **edited today:** leave it alone.

## 4. Report

Run `df -h /` again. Reply with one small table: what was cleaned, size freed, and free space before and after. If something failed, say which and why.
