# Debate Sorter

A tiny macOS menu bar app for policy debate. Set the name of the current round, pick AFF or NEG, and every `.docx` / `.cmir` file you download is automatically filed into a folder for that round.

```
<your destination folder>/
├── Round 3 vs Westview - AFF/
│   ├── 1AC.docx
│   └── 2AC blocks.docx
└── Round 4 vs Lane - NEG/
    └── Off case.cmir
```

## Features

- **Menu bar only.** No Dock icon; the icon shows the current round and side, e.g. `⚖️ Round 3 · AFF`. Long round names are shortened in the menu bar (set `MAX_NAME` in `debate_sorter.py`); the full name always shows at the top of the menu.
- **Set Round:** type a round name once and downloads start sorting.
- **AFF/NEG toggle:** one click to switch sides; the side is part of the folder name.
- **Pause / Resume** sorting for downloads that aren't for the round.
- **End Round** to stop sorting and reset.
- **Folders are chosen on first launch** with normal macOS folder pickers, and can be changed any time from **Change Folders…**. No paths are hard-coded.
- **Open Round Folder / Open Destination Folder** shortcuts to Finder.
- **Notifications** each time a file is filed.
- **Never overwrites:** duplicates become `file (1).docx`, `file (2).docx`, and so on.
- **Remembers state** across restarts (round, side, file count).
- **Fails safe:** if a folder isn't available (for example a cloud drive that isn't mounted), sorting pauses and you get a notification instead of silent errors.
- **macOS check:** on any other operating system the app, the build script and `setup.py` stop immediately with a clear error.
- Only finished downloads are moved. Browsers use temporary extensions (`.part`, `.crdownload`, `.download`) while downloading, and those are ignored.
- Only files downloaded **after** you set the round are moved, so older files in your downloads folder are left alone.

## Requirements

- macOS (other systems are not supported)
- Python 3.9+. Python 3.12 or 3.13 is the safest choice for building the `.app`, because py2app can lag behind brand-new Python releases.
- [`rumps`](https://github.com/jaredks/rumps) (menu bar framework) and [`py2app`](https://py2app.readthedocs.io/) (only needed to build the `.app`)

## Install

```bash
git clone https://github.com/<your-username>/debate-sorter.git
cd debate-sorter
```

### Option A: build the .app

```bash
bash build.sh
```

This creates a virtual environment, installs `rumps` and `py2app`, builds **Debate Sorter.app**, copies it to `/Applications`, and launches it.

To start it at login: System Settings → General → Login Items → **+** → choose **Debate Sorter**.

### Option B: run from source

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install rumps
python debate_sorter.py
```

## First launch: choosing folders

The first time it runs, two folder pickers appear:

1. **Downloads folder:** where your browser saves files (usually `~/Downloads`).
2. **Destination folder:** where the per-round folders will be created.

Tips for the picker:
- Press **Cmd+Shift+G** and paste a path to jump straight to a folder.
- Press **Cmd+Shift+.** to show hidden folders (some cloud drives keep shared folders in hidden directories).
- The two folders must be different.

Your choices are saved to `~/Library/Application Support/DebateSorter/config.json`, outside the repo, so personal paths never end up in version control. Use **Change Folders…** in the menu to pick again at any time.

### Config file

```json
{
  "downloads": "/Users/you/Downloads",
  "dest": "/Users/you/Documents/Speechdocs",
  "exts": [".docx", ".cmir"]
}
```

You can edit `exts` by hand to sort other file types, then quit and relaunch the app. Deleting `config.json` brings back the first-launch setup.

## App icon

`icon.icns` is bundled into the app by `setup.py`. To regenerate or tweak it (colors, glyph), edit and run:

```bash
pip install pillow numpy
python make_icon.py
```

This rewrites `icon.icns` and a `icon_preview.png` you can open to check the result.

## Usage

1. Click the ⚖️ icon → **Set Round…** and enter a name (for example `Round 3 vs Westview`).
2. Check the side with **Side: AFF**; click it to switch to NEG.
3. Download files as normal. Each matching file lands in `<destination>/<round name> - <side>/`.
4. When the round is over, choose **End Round**.

Switching sides mid-round affects files downloaded afterward; they go into the folder for the new side.

## Permissions

On first launch macOS will ask for access to your downloads folder and to the destination folder (for example a cloud drive). Allow both. If you denied one by accident, re-enable it under System Settings → Privacy & Security → Files and Folders.

## Troubleshooting

| Problem | Fix |
| --- | --- |
| "only runs on macOS" error | This app only supports macOS. |
| Files aren't moving | Make sure a round is set and sorting isn't paused (the icon shows ⏸ when paused). Check **Change Folders…** that the downloads folder matches your browser's setting. |
| "Sorting paused" notification | A folder isn't reachable. If the destination is on a cloud drive, make sure the drive app is running and the folder is available, then choose **Resume Sorting**. |
| Can't type in a dialog | Run the built `.app` rather than the script from a terminal; macOS focus rules are stricter for background processes. |
| No notifications | Allow notifications for Debate Sorter in System Settings → Notifications. They only work when running as the built `.app`. |
| Launch error mentioning a missing standard library module (for example `_math_integer`) | Your Python is newer than py2app supports. Rebuild using Python 3.12 or 3.13. |

## Privacy

Nothing leaves your computer. The app has no network access, and it only reads and moves files with the configured extensions between the two folders you choose. The included `.gitignore` also excludes config files, credentials, build output, and `.docx` / `.cmir` files so debate documents and personal paths are never committed by accident.

## How it works

A timer checks the downloads folder every 2 seconds. For each file with a configured extension that was created or modified after the round started, it creates `<round> - <side>` inside the destination folder if needed and moves the file there. State is saved as JSON next to the config in `~/Library/Application Support/DebateSorter/`.

## License

Add a `LICENSE` file (for example MIT) before publishing.