#!/bin/bash
# Installs the skills by linking them into ~/.claude/skills. Never replaces anything you already have.
#   ./install.sh            install
#   ./install.sh --update   get the newest version of everything
#   ./install.sh --remove   take the links out again
set -u
HERE="$(cd "$(dirname "$0")" && pwd -P)"
DEST="$HOME/.claude/skills"
REPLICA="$HERE/packs/replica-skill"
IMAGINE="$HERE/packs/imagine-skill"
MODE="${1:-}"
failed=0

ours() { [ -L "$1" ] && case "$(readlink "$1")" in "$HERE"/*) true ;; *) false ;; esac; }

link() {  # link <folder> <skill name>
  local to="$DEST/$2"
  if ours "$to"; then ln -sfn "$1" "$to"; echo "  ok        $2"
  elif [ -e "$to" ] || [ -L "$to" ]; then echo "  skipped   $2 (you already have one)"
  else ln -s "$1" "$to" && echo "  installed $2"; fi
}

fetch() {  # fetch <url> <folder>
  if [ -d "$2/.git" ]; then
    [ "$MODE" != --update ] || git -C "$2" pull -q --ff-only || { echo "  could not update $1"; failed=1; }
  else
    git clone -q --depth 1 "$1" "$2" || { echo "  could not download $1"; failed=1; }
  fi
}

case "$MODE" in
  ""|--update) ;;
  --remove)
    for l in "$DEST"/*; do ours "$l" && rm "$l" && echo "  removed   $(basename "$l")"; done
    echo "Done. You can now delete $HERE"
    exit 0 ;;
  *) echo "Usage: install.sh [--update | --remove]"; exit 1 ;;
esac

command -v git >/dev/null || { echo "git is missing. Run: xcode-select --install"; exit 1; }
if [ "$MODE" = --update ] && [ "${PULLED:-}" != 1 ]; then
  git -C "$HERE" pull -q --ff-only || { echo "Could not update this pack."; exit 1; }
  PULLED=1 exec "$HERE/install.sh" --update   # go on with the new version of this script
fi
mkdir -p "$DEST" "$HERE/packs"
fetch https://github.com/Jakeschincariol/replica-skill.git "$REPLICA"
fetch https://github.com/rufatmirza/imagine-skill.git "$IMAGINE"

for d in "$HERE"/skills/*/ "$REPLICA"/replica-*/; do
  [ -f "$d/SKILL.md" ] && link "${d%/}" "$(basename "$d")"
done
[ -f "$IMAGINE/SKILL.md" ] && link "$IMAGINE" imagine

if [ "$failed" = 1 ]; then echo "Some parts did not download. Check your internet and run this again."; exit 1; fi
echo "Done. Start a new Claude Code session and type /grill-me"
