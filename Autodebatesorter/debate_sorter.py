"""Debate Sorter: menu bar app that files finished .docx/.cmir downloads
into a per-round folder. Folders are chosen on first launch and stored
outside the repo, so no personal paths live in the code."""
import sys

if sys.platform != "darwin":  # checked before importing macOS-only libraries
    sys.exit(f"Debate Sorter only runs on macOS (detected: {sys.platform}).")

import json, shutil, subprocess, time, pathlib as P
import rumps

APP_DIR = P.Path.home() / "Library/Application Support/DebateSorter"
CONFIG, STATE = APP_DIR / "config.json", APP_DIR / "state.json"
MAX_NAME = 12  # max characters of the round name shown in the menu bar (0 = side only)
DEFAULTS = dict(downloads=str(P.Path.home() / "Downloads"), dest="", exts=[".docx", ".cmir"])


def osa(*lines):
    """Run AppleScript lines in the foreground so dialogs take keyboard focus."""
    script = ("tell current application", "activate", *lines, "end tell")
    args = [x for line in script for x in ("-e", line)]
    return subprocess.run(["osascript", *args], capture_output=True, text=True).stdout.strip()


def pick_folder(prompt, start):
    loc = ""
    if start and P.Path(start).exists():
        loc = ' default location POSIX file "%s"' % start.replace('"', '\\"')
    out = osa(f'POSIX path of (choose folder with prompt "{prompt}"{loc})')
    return out.rstrip("/") if out else ""


def configure(cfg):
    """Ask for both folders. Returns the saved config, or None if cancelled."""
    dl = pick_folder("Step 1 of 2: choose the folder your browser saves downloads to", cfg["downloads"])
    if not dl:
        return None
    dest = pick_folder("Step 2 of 2: choose the folder where round folders will be created",
                       cfg["dest"] or str(P.Path(dl).parent))
    if not dest:
        return None
    if P.Path(dest) == P.Path(dl):
        osa('display dialog "The two folders must be different." buttons {"OK"} default button 1')
        return None
    cfg = {**cfg, "downloads": dl, "dest": dest}
    APP_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(cfg, indent=2))
    return cfg


def load_config():
    cfg = dict(DEFAULTS)
    try: cfg.update(json.loads(CONFIG.read_text()))
    except Exception: pass
    if not cfg["dest"]:  # first launch
        cfg = configure(cfg)
        if not cfg:
            sys.exit("Setup cancelled: no folders chosen.")
    return cfg


def notify(sub, msg):
    try: rumps.notification("Debate Sorter", sub, msg)
    except Exception: pass


class Sorter(rumps.App):
    def __init__(self):
        self.cfg = load_config()
        self.st = dict(round="", side="AFF", since=0, paused=False, moved=0)
        try: self.st.update(json.loads(STATE.read_text()))
        except Exception: pass
        self.status = rumps.MenuItem("No round set")  # no callback = greyed-out label
        self.side_item = rumps.MenuItem("Side: AFF", callback=self.toggle_side)
        self.pause_item = rumps.MenuItem("Pause Sorting", callback=self.toggle_pause)
        super().__init__("⚖️", menu=[
            self.status, None,
            rumps.MenuItem("Set Round…", callback=self.set_round),
            self.side_item, self.pause_item, None,
            rumps.MenuItem("Open Round Folder", callback=self.open_round),
            rumps.MenuItem("Open Destination Folder", callback=lambda _: self.open(self.dest)),
            rumps.MenuItem("Change Folders…", callback=self.change_folders),
            rumps.MenuItem("End Round", callback=self.end_round)])
        self.refresh()
        self.timer = rumps.Timer(self.scan, 2)
        self.timer.start()

    @property
    def dest(self): return P.Path(self.cfg["dest"])

    @property
    def downloads(self): return P.Path(self.cfg["downloads"])

    def folder(self):
        return self.dest / f'{self.st["round"]} - {self.st["side"]}'

    @staticmethod
    def open(path):
        subprocess.run(["open", str(path)])

    def refresh(self):
        s = self.st
        tag = f'{s["round"]} · {s["side"]}' if s["round"] else ""   # full text, shown in the menu
        n = s["round"]
        if len(n) > MAX_NAME:  # long names get cut so macOS doesn't hide the icon
            n = (n[:MAX_NAME].rstrip() + "…") if MAX_NAME > 0 else ""
        bar = (f'{n} · {s["side"]}' if n else s["side"]) if s["round"] else ""
        self.title = ("⚖️ " + bar + (" ⏸" if s["paused"] else "")).strip()
        self.status.title = f'{tag} · {s["moved"]} filed' if tag else "No round set"
        self.side_item.title = "Side: " + s["side"]
        self.pause_item.title = "Resume Sorting" if s["paused"] else "Pause Sorting"
        APP_DIR.mkdir(parents=True, exist_ok=True)
        STATE.write_text(json.dumps(s))

    def set_round(self, _):
        n = osa('text returned of (display dialog "Round name" default answer "")')
        n = n.replace("/", "-").replace(":", "-").strip(". ")
        if n:
            self.st.update(round=n, since=time.time(), moved=0, paused=False)
            self.refresh()

    def toggle_side(self, _):
        self.st["side"] = "NEG" if self.st["side"] == "AFF" else "AFF"
        self.refresh()

    def toggle_pause(self, _):
        self.st["paused"] = not self.st["paused"]
        self.refresh()

    def change_folders(self, _):
        new = configure(dict(self.cfg))
        if new:
            self.cfg = new
            self.st["paused"] = False
            self.refresh()

    def open_round(self, _):
        if self.st["round"]:
            d = self.folder(); d.mkdir(exist_ok=True)
            self.open(d)
        else:
            self.open(self.dest)

    def end_round(self, _):
        self.st.update(round="", paused=False)
        self.refresh()

    def scan(self, _):
        s = self.st
        if not s["round"] or s["paused"]:
            return
        exts = {e.lower() for e in self.cfg["exts"]}
        try:
            for f in self.downloads.iterdir():
                if f.suffix.lower() not in exts:
                    continue
                info = f.stat()
                if max(info.st_mtime, info.st_birthtime) < s["since"]:
                    continue  # downloaded before this round started
                d = self.folder(); d.mkdir(exist_ok=True)
                dest, k = d / f.name, 1
                while dest.exists():  # never overwrite
                    dest = d / f"{f.stem} ({k}){f.suffix}"; k += 1
                shutil.move(f, dest)
                s["moved"] += 1
                notify(f'{s["round"]} · {s["side"]}', f"Filed {dest.name}")
            self.refresh()
        except Exception as e:  # e.g. Google Drive not mounted, folder deleted
            s["paused"] = True
            self.refresh()
            notify("Sorting paused", f"{type(e).__name__}: check your folders (Change Folders…)")


if __name__ == "__main__":
    Sorter().run()