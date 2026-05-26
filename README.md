# recent-folders-sync

A small launchd + Python setup for macOS that maintains a folder of
symlinks pointing to the **N most recently used folders** on your Mac.

Pair it with [SidebarFavorites](https://github.com/ivg-design/SidebarFavorites)
and you get a single, auto-updating **"Recently Used"** entry in the
Finder sidebar — with a real icon and one click away.

```
~/Documents/Recently Used/
├── 2025 Tax Return        → ~/Library/CloudStorage/OneDrive-…/2025 Tax Return
├── #Inbox                 → ~/Library/CloudStorage/OneDrive-…/Accounting/#Inbox
├── Accounting             → ~/Library/CloudStorage/OneDrive-…/Accounting
├── Downloads              → ~/Downloads
├── Documents              → ~/Documents
└── … (15 entries max)
```

## How it works

- A **launchd agent** watches three files that macOS updates whenever a
  folder is used:
  - `~/Library/Application Support/com.apple.sharedfilelist`
  - `~/Library/Preferences/com.apple.finder.plist`
  - `~/Library/Preferences/com.apple.LaunchServices.plist`
- When any of them change, it runs `sync_recent_folders.py`.
- The script queries Spotlight (`mdfind` /
  `kMDItemLastUsedDate`) for folders touched in the last 30 days,
  sorts them descending, picks the top 15, and replaces the symlinks in
  the target folder.

No timer, no polling — pure event-driven.

## Install

```bash
git clone https://github.com/<your-fork>/recent-folders-sync.git
cd recent-folders-sync
./install.sh
```

### ⚠️ Full Disk Access — the one gotcha

macOS protects `~/Desktop`, `~/Documents`, and `~/Downloads` via TCC.
A `python3` process spawned by `launchd` does **not** inherit Terminal's
Full Disk Access. Without an explicit FDA grant, the agent will exit
with code 1 and you'll see this in `/tmp/recentfolders.error.log`:

```
PermissionError: [Errno 1] Operation not permitted:
  '/Users/you/Documents/Recently Used'
```

To fix:

> **System Settings → Privacy & Security → Full Disk Access**
> → `+` → ⌘⇧G → enter `/usr/bin/python3` → enable the checkbox.

This is a per-Mac, one-time manual step. There is no programmatic way
to grant TCC permissions — that is the whole point of TCC.

## Combining with SidebarFavorites

1. Install [SidebarFavorites](https://github.com/ivg-design/SidebarFavorites)
2. Add a new sidebar entry pointing to `~/Documents/Recently Used`
3. Pick an SF Symbol icon, e.g. `clock.arrow.circlepath`

Done. The sidebar entry stays at a fixed path; its contents rotate.

## Customising

All knobs live at the top of `sync_recent_folders.py`:

| Constant | Meaning | Default |
|---|---|---|
| `TARGET_DIR` | Where the symlinks live | `~/Documents/Recently Used` |
| `MAX_FOLDERS` | How many entries to keep | `15` |
| `DAYS_BACK` | Spotlight window | `30` days |
| `EXCLUDE_PREFIXES` | Paths to filter out | `~/Library`, `/System`, … |
| `ALLOW_PREFIXES` | Exceptions to EXCLUDE (wins) | `~/Library/CloudStorage` |

The `ALLOW_PREFIXES` mechanism is what keeps OneDrive / iCloud / Dropbox
sync folders in the result — they live under `~/Library/CloudStorage`
which would otherwise be filtered by the blanket `~/Library` exclusion.

## Uninstall

```bash
./uninstall.sh
```

Leaves the target folder in place. If you no longer want any launchd
process to have FDA, remove `/usr/bin/python3` from the Full Disk Access
list manually.

## Debugging

```bash
tail /tmp/recentfolders.log /tmp/recentfolders.error.log

launchctl list | grep recentfolders         # exit code should be 0
launchctl unload ~/Library/LaunchAgents/com.user.recentfolders.plist
launchctl load   ~/Library/LaunchAgents/com.user.recentfolders.plist

mdfind -onlyin "$HOME" \
  'kMDItemContentType = "public.folder" && kMDItemLastUsedDate >= $time.today(-30d)' \
  | wc -l

python3 ~/Library/Scripts/sync_recent_folders.py
```

If `launchctl list` shows exit code 1 and the stderr log mentions
`Operation not permitted` on a path under `~/Documents`, `~/Desktop`,
or `~/Downloads` → see the FDA section above.

## Why not just use macOS's built-in "Recents"?

The Finder's *Recents* sidebar entry shows recent **files**, not folders.
The closest built-in equivalent is a saved Smart Folder, but that's a
`.savedSearch` file, not a real folder — SidebarFavorites can't put a
SF Symbol icon on it, and you can't drop one of its results into another
window via the sidebar. This setup gives you a real folder full of real
(sym)links, which behaves like any other Finder location.

## License

MIT — see `LICENSE`.
