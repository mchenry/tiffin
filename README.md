# Tiffin

Point Tiffin at a repository and it serves up a finished, double-click desktop app —
the way a tiffin box carries a complete meal to someone, ready to eat.

Tiffin is an **orchestrator**, not a new packager: it drives mature tools (PyInstaller to
freeze the Python runtime, a native WebKit shell for the window, `hdiutil` for the disk
image) and adds the opinionated glue that turns one of our Python + web-UI apps
(Miles, Storyboard, docent, everDraft, …) into something a non-developer can run.

## What it produces (macOS, no Apple account needed)

- A self-contained `AppName.app` with the Python runtime + dependencies bundled — nothing
  to install on the user's machine.
- A native window (WebKit) with its own Dock icon that boots the app's local server and
  opens its web UI. Microphone access is granted for voice apps.
- A first-run **bring-your-own-key** wizard: the user pastes their own API keys, saved
  under `~/Library/Application Support/<App>/` (never inside the read-only bundle).
- A `.zip` to hand out (download, double-click the app to run — one-time "Open Anyway" on
  first launch), **and** a `curl | bash` installer that side-steps macOS quarantine so even
  that first launch just works. A `.dmg` is optional (`--dmg`).

Code signing / notarization is an optional flag (`notarize`), off by default — the apps run
ad-hoc signed, with a documented one-time "Open Anyway" for the plain download path.

## What it produces (Windows, assumes Python is installed)

For Windows, Tiffin takes a lighter path: **no freeze and no compiled shell** — it ships the
app's source plus a `.bat` launcher that uses the user's own Python. Because nothing is
compiled, the Windows package can be built from any OS, including your Mac (`--windows-only`).

- `AppName-windows.zip` containing `AppName.bat`, a `README-Windows.txt`, and the app source
  under `app/`. One file to hand out.
- On first double-click the `.bat` creates a per-user venv under `%LOCALAPPDATA%\<App>\`,
  `pip install`s the app's `requirements.txt` (once), sets the TIFFIN_* contract, starts the
  server and opens the browser.
- The same first-run **bring-your-own-key** wizard and `TIFFIN_DATA` layout as macOS
  (data lives under `%LOCALAPPDATA%\<App>\data`). Likely-secret files (`*_key.txt`, `*.pem`,
  `keys.json`, `token.json`, …) are left out of the package — the user supplies keys via the
  wizard.

Trade-off vs. macOS: this relies on the user having Python 3 on PATH, so it's best for a
technical audience. A true self-contained Windows app (frozen + a WebView2 shell) would be a
separate, heavier backend.

## The runtime contract

A packaged app's entrypoint must start an HTTP server using these environment variables
Tiffin sets at launch:

- `TIFFIN_HOST` — bind address (always `127.0.0.1`).
- `TIFFIN_PORT` — port to listen on.
- `TIFFIN_DATA` — a writable directory for all user data (documents, caches, saved keys).

Read-only bundled assets (the `web/` UI, etc.) are found via PyInstaller's `sys._MEIPASS` when
frozen (macOS), else beside the entry file (Windows source build) — the standard
`BASE = getattr(sys, "_MEIPASS", HERE)` idiom covers both.

## Manifest (`tiffin.toml`)

```toml
[app]
name    = "Hello"          # display + window title
entry   = "server.py"      # the server entrypoint
port    = 8130             # TIFFIN_PORT the app will listen on
health  = "/"              # endpoint that returns 200 once the server is up
accent  = "#3b82f6"        # icon accent colour
icon    = "icon.png"       # optional 1024×1024 PNG; a lettered icon is generated if absent
include = ["web"]          # files/dirs to bundle alongside the frozen app

[keys]                     # optional: shown in the first-run BYO-key wizard
# LUMEN_API_KEY = "NCSA Lumen key"
```

## Usage

```bash
tiffin build examples/hello                  # macOS -> dist/Hello.app, Hello.zip, install.sh
tiffin build examples/hello --dmg            # also produce Hello.dmg
tiffin build examples/hello --windows        # macOS + Windows -> also Hello-windows.zip
tiffin build examples/hello --windows-only   # Windows only (buildable from any OS)
```
