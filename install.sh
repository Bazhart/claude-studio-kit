#!/usr/bin/env bash
# Install the kit's skills and slash commands into Claude Code.
#   ./install.sh                 everything
#   ./install.sh humanizer watch only these skills
# Existing folders with the same name are backed up to <name>.bak-<timestamp>, never overwritten silently.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
SKILLS="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}"
COMMANDS="${CLAUDE_COMMANDS_DIR:-$HOME/.claude/commands}"
STAMP="$(date +%Y%m%d-%H%M%S)"
mkdir -p "$SKILLS" "$COMMANDS"

want=("$@")
for dir in "$HERE"/skills/*/; do
  name="$(basename "$dir")"
  if [ ${#want[@]} -gt 0 ] && [[ ! " ${want[*]} " =~ " $name " ]]; then continue; fi
  if [ -e "$SKILLS/$name" ]; then mv "$SKILLS/$name" "$SKILLS/$name.bak-$STAMP"; echo "backed up existing $name"; fi
  cp -R "$dir" "$SKILLS/$name"
  echo "skill    $name -> $SKILLS/$name"
done

if [ ${#want[@]} -eq 0 ]; then
  for f in "$HERE"/commands/*.md; do
    cp "$f" "$COMMANDS/"
    echo "command  /$(basename "$f" .md) -> $COMMANDS"
  done
fi
echo "Done. Start a new Claude Code session to pick them up."
