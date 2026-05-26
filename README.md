# macos-finder-recent-folders

A macOS Finder sidebar entry called **"Recently Used"** that

- carries a **custom SF Symbol icon** of your choosing
  (e.g. `clock.arrow.circlepath`) instead of the generic grey folder
  glyph macOS forces on regular sidebar favorites, and
- **auto-updates its contents** to the 15 most recently used folders
  on your Mac — in real time, event-driven, no polling.

The icon comes from
[SidebarFavorites](https://github.com/ivg-design/SidebarFavorites) Many thanks to https://github.com/ivg-design.
The auto-rotating contents come from this repo: a small launchd + Python
setup that maintains a folder of symlinks to the N most recently used
folders.

Why both pieces? macOS gives you neither out of the box:

- Plain Finder sidebar favorites can't have a custom icon
  → SidebarFavorites solves that.
- The built-in *Recents* shows recent **files**, not folders, and a
  Smart Folder (`.savedSearch`) can't carry a custom icon either
  → this script solves that.

Together they give you one fixed sidebar slot, one recognisable icon,
and contents that follow how you actually work.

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
git clone https://github.com/Timihawk2021/macos-finder-recent-folders.git
cd macos-finder-recent-folders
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

## Setting up the icon (the whole point)

This is what makes the entry stand out in the sidebar — without it
you'd just have a folder of symlinks and a generic grey icon.

1. Install [SidebarFavorites](https://github.com/ivg-design/SidebarFavorites)
   and enable its Finder Sync Extension under
   *System Settings → Privacy & Security → Extensions → Finder Extensions*.
2. Open the SidebarFavorites Manager.
3. Add a new entry:
   - **Path**: `~/Documents/Recently Used`
   - **Icon**: an SF Symbol — `clock.arrow.circlepath` is the obvious
     fit; alternatives that work well: `clock.badge`, `arrow.uturn.backward.circle`,
     `square.stack.3d.up`.
   - **Color**: pick something distinct so the entry is recognisable at
     a glance.
4. Save. The entry appears in the Finder sidebar with your icon.

The sidebar slot itself stays fixed at that path — only the symlinks
inside rotate. The icon never gets touched by the sync script.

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

- The Finder's *Recents* sidebar entry shows recent **files**, not folders.
- A saved Smart Folder (`.savedSearch`) can show recent folders, but
  it's a file with a fixed icon — you can't give it a custom SF Symbol
  via SidebarFavorites, and it doesn't behave like a real folder when
  you interact with it (dragging into other windows, etc.).
- This setup gives you a **real folder** full of real symlinks with a
  **custom icon**, which behaves like any other Finder location.

## Acknowledgements

Huge thanks to [@ivg-design](https://github.com/ivg-design) for building
[SidebarFavorites](https://github.com/ivg-design/SidebarFavorites) —
without it, there would be no way to put a custom SF Symbol icon on a
Finder sidebar entry, and this whole project wouldn't have a reason to
exist. It's the missing macOS feature SidebarFavorites quietly fills.

## License

MIT — see `LICENSE`.
