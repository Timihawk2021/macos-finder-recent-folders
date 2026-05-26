#!/usr/bin/env python3
"""
sync_recent_folders.py

Maintains a folder of symlinks pointing to the N most recently used
folders on this Mac. Designed to be combined with SidebarFavorites
(https://github.com/ivg-design/SidebarFavorites) so that the resulting
folder shows up as a single, auto-updating "Recently used" entry in the
Finder sidebar.

Triggered via a launchd agent watching the system files that change when
folders are used (see com.user.recentfolders.plist).
"""

import subprocess
import sys
from pathlib import Path

# ── Configuration ─────────────────────────────────────────────────────────────
TARGET_DIR  = Path.home() / "Documents" / "Recently Used"
MAX_FOLDERS = 15
DAYS_BACK   = 30

# Paths to exclude from the result
EXCLUDE_PREFIXES = [
    str(TARGET_DIR),                        # never include the target itself
    str(Path.home() / "Library"),
    "/System", "/private", "/usr",
    "/bin", "/sbin", "/etc", "/var",
    "/tmp", "/cores", "/dev", "/opt",
    "/Volumes/com.apple",
]

# Exceptions that win over EXCLUDE_PREFIXES
# (CloudStorage holds OneDrive / iCloud / Dropbox sync folders — keep them)
ALLOW_PREFIXES = [
    str(Path.home() / "Library" / "CloudStorage"),
]


# ── Helpers ───────────────────────────────────────────────────────────────────
def should_exclude(path: str) -> bool:
    p = Path(path)
    # Hidden folders anywhere in the path (.Trash, .git, …)
    if any(part.startswith(".") for part in p.parts[1:]):
        return True
    # Allow-list wins over exclude-list
    for prefix in ALLOW_PREFIXES:
        if path == prefix or path.startswith(prefix + "/"):
            return False
    for prefix in EXCLUDE_PREFIXES:
        if path == prefix or path.startswith(prefix + "/"):
            return True
    return False


def get_last_used_date(path: str) -> str:
    r = subprocess.run(
        ["mdls", "-name", "kMDItemLastUsedDate", "-raw", path],
        capture_output=True, text=True,
    )
    return r.stdout.strip()


def get_recent_folders() -> list:
    query = (
        f'kMDItemContentType = "public.folder" '
        f'&& kMDItemLastUsedDate >= $time.today(-{DAYS_BACK}d)'
    )
    r = subprocess.run(
        ["mdfind", "-onlyin", str(Path.home()), query],
        capture_output=True, text=True,
    )
    if r.returncode != 0:
        print(f"mdfind error: {r.stderr}", file=sys.stderr)
        return []

    folders = [f.strip() for f in r.stdout.splitlines() if f.strip()]

    folder_dates = []
    for folder in folders:
        if not Path(folder).is_dir():
            continue
        if should_exclude(folder):
            continue
        date = get_last_used_date(folder)
        if date and date != "(null)":
            folder_dates.append((folder, date))

    folder_dates.sort(key=lambda x: x[1], reverse=True)
    return [f[0] for f in folder_dates[:MAX_FOLDERS]]


def sync_symlinks(folders: list):
    TARGET_DIR.mkdir(parents=True, exist_ok=True)

    # Remove stale symlinks (regular files left alone, e.g. .savedSearch)
    for item in TARGET_DIR.iterdir():
        if item.is_symlink():
            item.unlink()

    for folder in folders:
        name    = Path(folder).name
        link    = TARGET_DIR / name
        counter = 1
        while link.exists() or link.is_symlink():
            link = TARGET_DIR / f"{name} ({counter})"
            counter += 1
        try:
            link.symlink_to(folder)
        except OSError as e:
            print(f"Warning: symlink for {folder} failed: {e}", file=sys.stderr)


# ── Main ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    folders = get_recent_folders()
    sync_symlinks(folders)
    print(f"Done: {len(folders)} folders synced → {TARGET_DIR}")
