"""Debate Sorter: menu bar app that files finished .docx/.cmir downloads
into a per-round folder inside Speechdocs."""
import json, shutil, subprocess, pathlib as P
import rumps

SPEECH = P.Path("/Users/egt/Library/CloudStorage/GoogleDrive-etiongco@cps.edu/.shortcut-targets-by-id/18RFu45_gnVeN2TP1DYsnSQbDBMWMPKja/2026-2027 Northside Novices/Individual Work folders/Euan T | Work Folder/Speechdocs")
DL = P.Path.home() / "Downloads"   # change if Zen saves elsewhere
EXTS = {".docx", ".cmir"}
STATE = P.Path.home() / "Library/Application Support/DebateSorter/state.json"


def notify(sub, msg):
    try: rumps.notification("Debate Sorter", sub, msg)
    except Exception: pass


class Sorter(rumps.App):
    def __init__(self):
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
            rumps.MenuItem("Open Speechdocs", callback=lambda _: subprocess.run(["open", str(SPEECH)])),
            rumps.MenuItem("End Round", callback=self.end_round)])
        self.refresh()
        self.timer = rumps.Timer(self.scan, 2)
        self.timer.start()

    def folder(self):
        return SPEECH / f'{self.st["round"]} - {self.st["side"]}'

    def refresh(self):
        s = self.st
        tag = f'{s["round"]} · {s["side"]}' if s["round"] else ""
        self.title = ("⚖️ " + tag + (" ⏸" if s["paused"] else "")).strip()
        self.status.title = f'{tag} · {s["moved"]} filed' if tag else "No round set"
        self.side_item.title = "Side: " + s["side"]
        self.pause_item.title = "Resume Sorting" if s["paused"] else "Pause Sorting"
        STATE.parent.mkdir(parents=True, exist_ok=True)
        STATE.write_text(json.dumps(s))

    def set_round(self, _):
        script = ['tell current application', 'activate',
                  'text returned of (display dialog "Round name" default answer "")',
                  'end tell']
        args = [x for line in script for x in ("-e", line)]
        n = subprocess.run(["osascript", *args], capture_output=True, text=True).stdout.strip()
        n = n.replace("/", "-").replace(":", "-")
        if n:
            import time
            self.st.update(round=n, since=time.time(), moved=0, paused=False)
            self.refresh()

    def toggle_side(self, _):
        self.st["side"] = "NEG" if self.st["side"] == "AFF" else "AFF"
        self.refresh()

    def toggle_pause(self, _):
        self.st["paused"] = not self.st["paused"]
        self.refresh()

    def open_round(self, _):
        if self.st["round"]:
            d = self.folder(); d.mkdir(exist_ok=True)
            subprocess.run(["open", str(d)])
        else:
            subprocess.run(["open", str(SPEECH)])

    def end_round(self, _):
        self.st.update(round="", paused=False)
        self.refresh()

    def scan(self, _):
        s = self.st
        if not s["round"] or s["paused"]:
            return
        try:
            for f in DL.iterdir():
                if f.suffix.lower() not in EXTS:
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
        except Exception as e:  # e.g. Google Drive not mounted
            s["paused"] = True
            self.refresh()
            notify("Sorting paused", f"{type(e).__name__}: is Google Drive running?")


if __name__ == "__main__":
    Sorter().run()
