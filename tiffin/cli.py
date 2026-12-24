"""Tiffin CLI: point at a repo, get a double-click macOS app (.zip + install.sh).

    python3 -m tiffin build <repo> [--out DIR] [--url URL] [--dmg] [--freeze-only]
                                   [--windows | --windows-only]

macOS builds a self-contained, frozen .app (needs macOS + Xcode CLT). Windows ships the app
source + a .bat launcher that uses the user's own Python — no freeze, buildable from any OS.
"""

import argparse
import os
import shutil
import sys

from .bundle_macos import build_app
from .bundle_windows import build_windows
from .dmg import make_dmg, make_zip, write_installer
from .freeze import freeze
from .manifest import load_manifest

RUNTIME = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runtime")


def vendor(args):
    """Copy the Tiffin runtime helper (tiffin_keys.py) into a repo so its server can import it."""
    src = os.path.join(RUNTIME, "tiffin_keys.py")
    dst = os.path.join(os.path.abspath(args.repo), "tiffin_keys.py")
    shutil.copyfile(src, dst)
    print(f"vendored tiffin_keys.py -> {dst}")


def build(args):
    m = load_manifest(args.repo)
    out = os.path.abspath(args.out or os.path.join(m.repo, "dist"))
    os.makedirs(out, exist_ok=True)
    print(f"🍱 Tiffin: packaging {m.name}  (entry {m.entry}, port {m.port})")

    made = []

    # ---- macOS: frozen, self-contained .app ----
    if not args.windows_only:
        print("① freezing the Python runtime…")
        frozen_dir, exe = freeze(m, out)
        print(f"   frozen: {exe}")
        if args.freeze_only:
            return

        print("② building the macOS app…")
        app = build_app(m, frozen_dir, out)
        print(f"   app: {app}")

        print("③ packaging macOS for distribution…")
        zip_path = make_zip(app, out, m.safe_name)
        print(f"   zip: {zip_path}")
        made.append(f"{m.safe_name}.zip (macOS — double-click to run)")
        if args.dmg:
            dmg = make_dmg(app, out, m.safe_name, m.name)
            print(f"   dmg: {dmg}")
        installer = write_installer(m, out, args.url)
        print(f"   installer: {installer}  (set the real download URL with --url)")

        if not args.keep_build:
            for name in ("buildvenv", "dist", "work"):
                shutil.rmtree(os.path.join(out, name), ignore_errors=True)

    # ---- Windows: source + .bat launcher, uses the user's own Python ----
    if args.windows or args.windows_only:
        print("④ packaging the Windows distribution (assumes Python installed)…")
        win_zip = build_windows(m, out)
        print(f"   zip: {win_zip}")
        made.append(f"{m.safe_name}-windows.zip (Windows — needs Python 3)")

    print("\n✅ Done. Hand out:")
    for item in made:
        print(f"   • {item}")


def main(argv=None):
    p = argparse.ArgumentParser(prog="tiffin", description="Serve a repo up as a double-click app.")
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="package a repo into a desktop app")
    b.add_argument("repo", help="path to the app repo (must contain tiffin.toml)")
    b.add_argument("--out", help="output directory (default: <repo>/dist)")
    b.add_argument("--url", default="https://REPLACE-ME.example", help="base URL where the zip + install.sh will be hosted")
    b.add_argument("--dmg", action="store_true", help="also build a macOS .dmg (zip-only by default)")
    b.add_argument("--keep-build", action="store_true", help="keep build intermediates (buildvenv/, dist/, work/)")
    b.add_argument("--freeze-only", action="store_true", help="stop after the macOS freeze stage")
    wg = b.add_mutually_exclusive_group()
    wg.add_argument("--windows", action="store_true", help="also build a Windows package (assumes the user has Python)")
    wg.add_argument("--windows-only", action="store_true", help="build only the Windows package (no macOS, buildable from any OS)")
    b.set_defaults(func=build)

    v = sub.add_parser("vendor", help="copy the Tiffin key-wizard helper into a repo")
    v.add_argument("repo", help="path to the app repo")
    v.set_defaults(func=vendor)

    args = p.parse_args(argv)
    try:
        args.func(args)
    except Exception as e:                                # noqa: BLE001
        print(f"\n✗ {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
