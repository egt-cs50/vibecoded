#!/usr/bin/env python3
"""Show the web apps listening on this Mac. Run: python3 port_dashboard.py
Web apps are shared on your tailnet while this runs. Use --local to turn that off."""
import html
import http.client
import json
import os
import re
import shutil
import signal
import ssl
import subprocess
import sys
import threading
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8765
TAILSCALE = shutil.which("tailscale") or "/Applications/Tailscale.app/Contents/MacOS/Tailscale"


def tailscale(*args):
    """Return the JSON output of a tailscale command, or {} if unavailable."""
    try:
        out = subprocess.run([TAILSCALE, *args, "--json"], capture_output=True,
                             text=True, timeout=5).stdout
        return json.loads(out) or {}
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return {}


def allowed_hosts():
    names = ["localhost", "127.0.0.1"]
    full = ((tailscale("status").get("Self") or {}).get("DNSName") or "").rstrip(".")
    if full:
        names += [full, full.split(".")[0]]
    return {f"{n}:{PORT}" for n in names}


HOSTS = set()


def lsof(*args):
    try:
        return subprocess.run(["lsof", "-nP", "+c", "0", *args],
                              capture_output=True, text=True,
                              errors="replace", timeout=10).stdout
    except subprocess.TimeoutExpired:
        return ""


def listening():
    """Return {port: {pid, name, hosts}} for listening TCP sockets."""
    found, pid, name, kind = {}, None, "", "IPv4"
    for line in lsof("-iTCP", "-sTCP:LISTEN", "-Fpctn").splitlines():
        tag, value = line[0], line[1:]
        if tag == "p":
            pid = int(value)
        elif tag == "c":
            name = value
        elif tag == "t":
            kind = value
        elif tag == "n":
            host, port = value.rsplit(":", 1)
            host = host.strip("[]")
            wildcard = host in ("*", "0.0.0.0", "::")
            if host in ("*", "0.0.0.0", "::"):
                host = "::1" if kind == "IPv6" else "127.0.0.1"
            entry = found.setdefault(int(port), {"pid": pid, "name": name, "hosts": set(), "open": False})
            entry["open"] |= wildcard or host.startswith("100.")
            entry["hosts"].add(host)
    return found


def folders(pids):
    """Return {pid: working directory}."""
    result, pid = {}, None
    if pids:
        out = lsof("-a", "-p", ",".join(map(str, pids)), "-d", "cwd", "-Fpn")
        for line in out.splitlines():
            if line[0] == "p":
                pid = int(line[1:])
            elif line[0] == "n":
                result[pid] = line[1:].replace(os.path.expanduser("~"), "~", 1)
    return result


def fetch(scheme, host, port, path="/"):
    if scheme == "https":
        conn = http.client.HTTPSConnection(host, port, timeout=1.5,
                                           context=ssl._create_unverified_context())
    else:
        conn = http.client.HTTPConnection(host, port, timeout=1.5)
    try:
        conn.request("GET", path, headers={"Accept": "text/html"})
        res = conn.getresponse()
        return res.status, res.headers, res.read(65536).decode("utf-8", "replace")
    finally:
        conn.close()


def probe(item):
    port, info = item
    for host in sorted(info["hosts"]):
        best = None
        for scheme in ("http", "https"):
            try:
                status, headers, body = fetch(scheme, host, port)
                # Follow redirects that stay on this server
                for _ in range(3):
                    target = headers.get("Location", "")
                    if not (300 <= status < 400 and target.startswith("/")
                            and not target.startswith("//")):
                        break
                    status, headers, body = fetch(scheme, host, port, target)
            except (OSError, http.client.HTTPException, ValueError):
                continue
            best = (scheme, status, headers, body)
            if status != 400:  # 400 may mean the port expects HTTPS
                break
        if best:
            scheme, status, headers, body = best
            if "AirTunes" in headers.get("Server", ""):  # macOS AirPlay
                return None
            match = re.search(r"<title[^>]*>(.*?)</title>", body, re.I | re.S)
            shown = "localhost" if host in ("127.0.0.1", "::1") else host
            if ":" in shown:
                shown = f"[{shown}]"
            return {"port": port, "pid": info["pid"], "process": info["name"],
                    "status": status, "open": info["open"], "url": f"{scheme}://{shown}:{port}/",
                    "title": html.unescape(match.group(1)).strip() if match else ""}
    return None


def scan():
    ports = {p: i for p, i in listening().items() if i["pid"] != os.getpid()}
    with ThreadPoolExecutor(max_workers=20) as pool:
        apps = [a for a in pool.map(probe, ports.items()) if a]
    cwd = folders({a["pid"] for a in apps})
    shared = tailscale("serve", "status").get("TCP") or {}
    for app in apps:
        app["folder"] = cwd.get(app["pid"], "")
        app["shared"] = shared.get(str(app["port"]))
    return sorted(apps, key=lambda a: a["port"])


PAGE = """<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Running servers</title>
<style>
:root{color-scheme:light dark;--bg:#eceff4;--fg:#2e3440;--dim:#4c566a;--row:#fff;--port:#3b6391}
@media(prefers-color-scheme:dark){:root{--bg:#2e3440;--fg:#eceff4;--dim:#b8c2d6;--row:#3b4252;--port:#88c0d0}}
body{background:var(--bg);color:var(--fg);font:16px/1.4 system-ui;max-width:46rem;margin:2rem auto;padding:0 1rem}
h1{font-size:1.25rem}
a{display:flex;gap:1.5rem;align-items:center;background:var(--row);color:inherit;text-decoration:none;padding:.9rem 1.2rem;margin:.5rem 0;border-radius:6px}
a:hover,a:focus-visible{outline:2px solid var(--port)}
b{font:600 1.8rem ui-monospace,monospace;color:var(--port);min-width:6ch}
a div{min-width:0;overflow-wrap:anywhere}
small{display:block;color:var(--dim)}
input{width:100%;box-sizing:border-box;font:inherit;padding:.6rem}
</style>
<h1>Running servers</h1>
<input id="q" type="search" placeholder="Filter by port, title, process or folder">
<p id="msg">Scanning…</p>
<div id="list"></div>
<script>
let apps = null;
const remote = !["localhost", "127.0.0.1"].includes(location.hostname);
function el(tag, text) { const e = document.createElement(tag); e.textContent = text; return e; }
function draw() {
  if (!apps) return;
  const shown = apps.filter(a => [a.port, a.title, a.process, a.folder].join(" ")
    .toLowerCase().includes(q.value.toLowerCase()));
  msg.textContent = shown.length ? "" : "No matching web apps. Start a server and it will appear here.";
  list.replaceChildren(...shown.map(a => {
    const link = el("a", ""), info = el("div", "");
    let url = a.url, hint = "";
    if (remote) {
      const u = new URL(a.url);
      u.hostname = location.hostname;
      if (a.shared && a.shared.HTTPS) u.protocol = "https:";
      if (a.shared && a.shared.HTTP) u.protocol = "http:";
      url = a.open || a.shared ? u.href : "";
      if (!url) hint = `Local only. On the Mac, run: tailscale serve --bg --tcp=${a.port} tcp://localhost:${a.port}`;
    }
    if (url) { link.href = url; link.target = "_blank"; }
    info.append(el("strong", a.title || a.process),
      el("small", `${a.process}, PID ${a.pid}, status ${a.status}`),
      el("small", a.folder), el("small", hint));
    link.append(el("b", a.port), info);
    return link;
  }));
}
async function refresh() {
  try { apps = await (await fetch("/api/servers")).json(); draw(); }
  catch { msg.textContent = "Dashboard stopped. Run port_dashboard.py again."; }
  setTimeout(refresh, 5000);
}
q.oninput = draw;
refresh();
</script>
"""


def serve(*args):
    """Run tailscale serve; report failures and return True on success."""
    try:
        res = subprocess.run([TAILSCALE, "serve", *args], capture_output=True,
                             text=True, timeout=15)
        if res.returncode == 0:
            return True
        error = res.stderr.strip() or res.stdout.strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        error = str(exc)
    print(f"tailscale serve {' '.join(args)} failed: {error}")
    return False


def autoshare(stop):
    """Share the dashboard and every local-only web app; undo on exit."""
    mine, failed = set(), set()
    dashboard = serve("--bg", f"--http={PORT}", f"localhost:{PORT}")
    try:
        while not stop.is_set():
            for app in scan():
                port = app["port"]
                if not (app["open"] or app["shared"] or port in failed):
                    if serve("--bg", f"--tcp={port}", f"tcp://localhost:{port}"):
                        mine.add(port)
                        print(f"Shared port {port}")
                    else:
                        failed.add(port)
            running = listening()
            for port in list(mine):
                if port not in running and serve(f"--tcp={port}", "off"):
                    mine.discard(port)
            stop.wait(5)
    finally:
        for port in mine:
            serve(f"--tcp={port}", "off")
        if dashboard:
            serve(f"--http={PORT}", "off")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Reject other hostnames (blocks DNS rebinding)
        host = (self.headers.get("Host") or "").lower()
        if host not in HOSTS:
            HOSTS.update(allowed_hosts())  # Tailscale may have started late
        if host not in HOSTS:
            return self.send_error(403)
        if self.path == "/":
            body, kind = PAGE.encode(), "text/html; charset=utf-8"
        elif self.path == "/api/servers":
            body, kind = json.dumps(scan()).encode(), "application/json"
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    url = f"http://localhost:{PORT}/"
    try:
        server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    except OSError:
        print(f"Port {PORT} is in use. If the dashboard is already running, open {url}")
        raise SystemExit(1)
    print(f"Dashboard at {url} (Ctrl+C to stop)")
    webbrowser.open(url)
    stop = threading.Event()
    sharer = threading.Thread(target=autoshare, args=(stop,))
    if "--local" not in sys.argv:
        sharer.start()

    def quit_cleanly(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, quit_cleanly)
    signal.signal(signal.SIGHUP, quit_cleanly)  # terminal window closed
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop.set()
        if sharer.is_alive():
            sharer.join()
