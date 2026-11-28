#!/usr/bin/env bash
# Stack Scout installer, for any Claude Code surface (terminal, VS Code, desktop) where
# `/plugin install` is not available. Copies the skill and the /stack-scout command into your
# Claude config folder. No hooks, no settings.json change.
#
#   ./install.sh               install, or update to this copy (safe to run again)
#   ./install.sh --uninstall   remove exactly what it added
#
# Config folder: $CLAUDE_CONFIG_DIR if set, else ~/.claude. Needs Python 3.10 or newer (the skill's
# scripts). Nothing is changed unless every check passes first.
set -euo pipefail

src="$(cd "$(dirname "$0")" && pwd)"
cfg="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
skill="$cfg/skills/stack-scout"
command="$cfg/commands/stack-scout.md"
marker="$skill/.stack-scout"
mode="${1:-install}"
version="$(sed -n 's/.*"version": *"\([^"]*\)".*/\1/p' "$src/.claude-plugin/plugin.json" | head -n 1)"

stop() { echo "Stopped: $1; nothing was changed." >&2; exit 1; }

hash_of() {  # read from stdin: with a file name, sha256sum escapes paths holding a backslash (Windows) as "\<hash>"
  if command -v sha256sum >/dev/null 2>&1; then sha256sum < "$1" | cut -d' ' -f1
  else shasum -a 256 < "$1" | cut -d' ' -f1; fi
}

marked_hash() { sed -n 's/^command-sha256: //p' "$marker" 2>/dev/null || true; }

py=""
for c in python3 python; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >/dev/null 2>&1; then
    py="$c"; break
  fi
done

if [ "$mode" = "--uninstall" ]; then
  if [ -d "$skill" ] && [ ! -f "$marker" ]; then stop "$skill is not ours (no $marker)"; fi
  if [ -f "$command" ]; then
    if [ -f "$marker" ] && [ "$(hash_of "$command")" = "$(marked_hash)" ]; then
      rm -f "$command"; echo "removed $command"
    else
      echo "left in place: $command (changed since install, or not ours)"
    fi
  fi
  if [ -d "$skill" ]; then rm -rf "$skill"; echo "removed $skill"; fi
  echo "Removed Stack Scout"
  exit 0
fi

# Every check before any change.
if [ -z "$py" ]; then stop "Python 3.10 or newer is needed for the skill's scripts. Install it first"; fi
if [ -e "$skill" ] && [ ! -f "$marker" ]; then stop "$skill exists and is not ours"; fi
if [ -f "$command" ]; then
  if ! { [ -f "$marker" ] && [ "$(hash_of "$command")" = "$(marked_hash)" ]; }; then
    stop "$command exists and is not ours"
  fi
fi

mkdir -p "$cfg/skills" "$cfg/commands"
rm -rf "$skill"
cp -R "$src/skills/stack-scout" "$skill"
find "$skill" -name "__pycache__" -type d -prune -exec rm -rf {} +
echo "copied the skill to $skill"
cp "$src/commands/stack-scout.md" "$command"
echo "copied the command to $command"
printf 'Installed by Stack Scout %s. Remove with install.sh --uninstall.\ncommand-sha256: %s\n' \
  "$version" "$(hash_of "$command")" > "$marker"
echo "Installed Stack Scout $version"
