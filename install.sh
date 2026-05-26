#!/usr/bin/env bash
# install.sh — install sync_recent_folders.py + launchd agent
set -euo pipefail

REPO_DIR="$(cd "$(dirname "$0")" && pwd)"

SCRIPT_SRC="$REPO_DIR/sync_recent_folders.py"
PLIST_SRC="$REPO_DIR/com.user.recentfolders.plist"

SCRIPT_DST="$HOME/Library/Scripts/sync_recent_folders.py"
PLIST_DST="$HOME/Library/LaunchAgents/com.user.recentfolders.plist"

TARGET_DIR="$HOME/Documents/Recently Used"

mkdir -p "$HOME/Library/Scripts" "$HOME/Library/LaunchAgents" "$TARGET_DIR"

cp "$SCRIPT_SRC" "$SCRIPT_DST"
chmod +x "$SCRIPT_DST"

# Substitute __HOME__ → $HOME in the plist
sed "s|__HOME__|$HOME|g" "$PLIST_SRC" > "$PLIST_DST"

# (Re)load the launch agent
launchctl unload "$PLIST_DST" 2>/dev/null || true
launchctl load   "$PLIST_DST"

cat <<EOF

Installed:
  Script: $SCRIPT_DST
  Agent:  $PLIST_DST
  Target: $TARGET_DIR

⚠️  IMPORTANT — Full Disk Access required:
    System Settings → Privacy & Security → Full Disk Access
    → add /usr/bin/python3 and enable the checkbox.

    Without this, the launchd-spawned python3 cannot write into
    ~/Documents / ~/Desktop / ~/Downloads (TCC protection), and the
    agent will exit with code 1.

Verify:
    launchctl list | grep recentfolders   # exit code should be 0
    tail /tmp/recentfolders.log           # should say "Done: N folders…"
    ls "$TARGET_DIR"                      # should contain fresh symlinks
EOF
