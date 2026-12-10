# Port Dashboard

A single-file Python dashboard for the web apps running on your Mac, with optional access from your other devices through Tailscale.

## Features

- Finds listening TCP ports and keeps the ones that answer HTTP or HTTPS
- Shows each app’s port, page title, process, PID, status code and folder
- Filters the list and rescans automatically
- Shares the dashboard and local-only web apps on your tailnet while it runs

## Requirements

- macOS (uses the built-in `lsof`)
- Python 3, with no extra packages
- [Tailscale](https://tailscale.com), only for access from other devices

## Usage

```sh
python3 port_dashboard.py          # dashboard plus Tailscale sharing
python3 port_dashboard.py --local  # this Mac only
```

The dashboard opens at <http://localhost:8765>. From another device on your tailnet, open `http://<mac-name>:8765`. Press Ctrl+C to stop.

To use a different port, change `PORT` near the top of the script.

## Security

By default, **every local-only web app the dashboard finds is shared on your tailnet**, including admin and debug pages. Anyone your tailnet allows to reach this Mac can open them and see the folder names on the dashboard. Use `--local` if you don’t want that.

`--local` stops new sharing. It does not remove shares that already exist.

## Troubleshooting

- **Shares left behind after a force quit:** run `tailscale serve reset`. This clears all Serve settings on the Mac.
- **A shared app won’t load:** it may reject the Mac’s Tailscale name or listen only on IPv6. Check its host settings.
- **An app is missing:** without `sudo`, `lsof` generally lists only your own processes.
