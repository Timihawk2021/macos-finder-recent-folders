#!/usr/bin/env bash
# uninstall.sh — remove the launchd agent and script (keeps the target folder)
set -euo pipefail

PLIST="$HOME/Library/LaunchAgents/com.user.recentfolders.plist"
SCRIPT="$HOME/Library/Scripts/sync_recent_folders.py"

launchctl unload "$PLIST" 2>/dev/null || true
rm -f "$PLIST" "$SCRIPT"

echo "Removed launch agent and script."
echo "Target folder ~/Documents/Recently Used left in place."
echo "Remove /usr/bin/python3 from Full Disk Access if you no longer need it."
