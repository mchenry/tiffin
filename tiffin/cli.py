"""Tiffin CLI: point at a repo, get a double-click macOS app (.zip + install.sh).

    python3 -m tiffin build <repo> [--out DIR] [--url URL] [--dmg] [--freeze-only]
"""

import argparse
import os
import shutil
import sys

from .bundle_macos import build_app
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

    print("① freezing the Python runtime…")
    frozen_dir, exe = freeze(m, out)
    print(f"   frozen: {exe}")
    if args.freeze_only:
        return

    print("② building the macOS app…")
    app = build_app(m, frozen_dir, out)
    print(f"   app: {app}")

    print("③ packaging for distribution…")
    zip_path = make_zip(app, out, m.safe_name)
    print(f"   zip: {zip_path}")
    if args.dmg:
        dmg = make_dmg(app, out, m.safe_name, m.name)
        print(f"   dmg: {dmg}")
    installer = write_installer(m, out, args.url)
    print(f"   installer: {installer}  (set the real download URL with --url)")

    if not args.keep_build:
        for name in ("buildvenv", "dist", "work"):
            shutil.rmtree(os.path.join(out, name), ignore_errors=True)

    print(f"\n✅ Done. Hand out {m.safe_name}.zip (double-click to run), or host it + install.sh for a one-line install.")


def main(argv=None):
    p = argparse.ArgumentParser(prog="tiffin", description="Serve a repo up as a double-click app.")
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="package a repo into a desktop app")
    b.add_argument("repo", help="path to the app repo (must contain tiffin.toml)")
    b.add_argument("--out", help="output directory (default: <repo>/dist)")
    b.add_argument("--url", default="https://REPLACE-ME.example", help="base URL where the zip + install.sh will be hosted")
    b.add_argument("--dmg", action="store_true", help="also build a .dmg (zip-only by default)")
    b.add_argument("--keep-build", action="store_true", help="keep build intermediates (buildvenv/, dist/, work/)")
    b.add_argument("--freeze-only", action="store_true", help="stop after the freeze stage")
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
