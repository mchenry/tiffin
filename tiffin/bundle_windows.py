"""Build a Windows distribution for a Tiffin-ready app, assuming the user has Python installed.

Unlike the macOS path there is no freeze and no compiled shell: we ship the app's source plus a
.bat bootstrap that, on first run, creates a per-user venv, installs the app's requirements, sets
the TIFFIN_* runtime contract, launches the server and opens the browser. Because nothing is
compiled, this package can be produced on any OS (including from a Mac).

Output: <out>/<SafeName>-windows.zip — the single file to hand a Windows user. It contains a
<SafeName>/ folder with app/ (the source), <SafeName>.bat (double-click to run) and a README.
"""

import os
import shutil

TEMPLATES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")
RUNTIME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runtime")

# Never shipped: VCS, build outputs, venvs, caches, editor/OS cruft.
_SKIP_DIRS = {".git", ".hg", ".svn", "dist", "build", "buildvenv", "work", "appwork",
              ".venv", "venv", "env", "__pycache__", ".idea", ".vscode", ".mypy_cache",
              ".pytest_cache", "node_modules", ".tiffin-dev"}
_SKIP_FILES = {".DS_Store", "Thumbs.db"}
# Never shipped: likely-secret files (the user supplies keys via the first-run wizard instead).
_SECRET_NAMES = {"keys.json", "token.json", "oauth_client.json", "users.csv"}


def _is_secret(fn: str) -> bool:
    low = fn.lower()
    return (fn in _SECRET_NAMES or low.endswith(".pem") or low.endswith("_key.txt")
            or low.endswith(".key"))


def _render(name: str, repl: dict) -> str:
    with open(os.path.join(TEMPLATES, name), encoding="utf-8") as fh:
        text = fh.read()
    for k, v in repl.items():
        text = text.replace(k, str(v))
    return text


def build_windows(m, out_dir: str) -> str:
    """Stage the app source + launcher and zip it. Returns the path to <SafeName>-windows.zip."""
    out_dir = os.path.abspath(out_dir)
    safe = m.safe_name
    stage = os.path.join(out_dir, safe)          # in-zip top-level folder
    appdir = os.path.join(stage, "app")
    shutil.rmtree(stage, ignore_errors=True)
    os.makedirs(appdir)

    # Manifest-declared paths never to ship (e.g. live data/, responses/), matched by top-level name.
    exclude = set(m.exclude or [])
    skipped_secrets = []

    def _ignore(dirpath, names):
        ig = set()
        for n in names:
            full = os.path.join(dirpath, n)
            if os.path.isdir(full):
                if n in _SKIP_DIRS:
                    ig.add(n)
            elif n in _SKIP_FILES:
                ig.add(n)
            elif _is_secret(n):
                ig.add(n)
                skipped_secrets.append(os.path.relpath(full, m.repo))
        return ig

    # Copy the app source into app/ (so server.py finds web/ and tiffin_keys.py beside it).
    for entry in os.listdir(m.repo):
        if entry in _SKIP_DIRS or entry in _SKIP_FILES or entry in exclude:
            continue
        src = os.path.join(m.repo, entry)
        dst = os.path.join(appdir, entry)
        if os.path.isdir(src):
            shutil.copytree(src, dst, ignore=_ignore)
        elif _is_secret(entry):
            skipped_secrets.append(entry)
        else:
            shutil.copy2(src, dst)

    # Ensure the key-wizard helper is present even if the repo hasn't vendored it.
    if not os.path.isfile(os.path.join(appdir, "tiffin_keys.py")):
        shutil.copyfile(os.path.join(RUNTIME, "tiffin_keys.py"),
                        os.path.join(appdir, "tiffin_keys.py"))

    entry_bat = m.entry.replace("/", "\\")
    repl = {"@@APPNAME@@": m.name, "@@PORT@@": m.port, "@@ENTRY@@": entry_bat}
    with open(os.path.join(stage, f"{safe}.bat"), "w", encoding="utf-8", newline="\r\n") as fh:
        fh.write(_render("win_launcher.bat", repl))
    with open(os.path.join(stage, "README-Windows.txt"), "w", encoding="utf-8", newline="\r\n") as fh:
        fh.write(_render("win_readme.txt", repl))

    if skipped_secrets:
        print("   (left secrets out of the Windows package: " + ", ".join(sorted(set(skipped_secrets))) + ")")

    zip_base = os.path.join(out_dir, f"{safe}-windows")
    zip_path = shutil.make_archive(zip_base, "zip", root_dir=out_dir, base_dir=safe)
    shutil.rmtree(stage, ignore_errors=True)
    return zip_path
