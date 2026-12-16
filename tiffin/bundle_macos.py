"""Assemble a macOS .app around the frozen server: compile the Swift webview shell, build the
icon, drop in the frozen runtime, write Info.plist, and ad-hoc sign."""

import os
import shutil
import subprocess
import sys

from .manifest import _hex_to_rgb

TEMPLATES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")


def _run(args, **kw):
    subprocess.check_call(args, **kw)


def _render(name: str, repl: dict) -> str:
    with open(os.path.join(TEMPLATES, name), encoding="utf-8") as fh:
        text = fh.read()
    for k, v in repl.items():
        text = text.replace(k, str(v))
    return text


def _make_icon(m, work: str) -> str:
    """Return a path to a 1024 PNG: the app's own icon.png if given, else a generated lettered one."""
    if m.icon:
        p = os.path.join(m.repo, m.icon)
        if os.path.isfile(p):
            return p
    r, g, b = _hex_to_rgb(m.accent)
    letter = next((c for c in m.name if c.isalnum()), "A").upper()
    swift = os.path.join(work, "make_icon.swift")
    with open(swift, "w", encoding="utf-8") as fh:
        fh.write(_render("make_icon.swift", {"@@R@@": r, "@@G@@": g, "@@B@@": b, "@@LETTER@@": letter}))
    tool = os.path.join(work, "make_icon")
    _run(["swiftc", "-O", "-o", tool, swift])
    png = os.path.join(work, "icon.png")
    _run([tool, png])
    return png


def _write_icns(png: str, work: str, out_icns: str):
    iconset = os.path.join(work, "Icon.iconset")
    os.makedirs(iconset, exist_ok=True)
    for s in (16, 32, 128, 256, 512):
        _run(["sips", "-z", str(s), str(s), png, "--out", os.path.join(iconset, f"icon_{s}x{s}.png")],
             stdout=subprocess.DEVNULL)
        _run(["sips", "-z", str(s * 2), str(s * 2), png, "--out", os.path.join(iconset, f"icon_{s}x{s}@2x.png")],
             stdout=subprocess.DEVNULL)
    _run(["iconutil", "-c", "icns", iconset, "-o", out_icns])


def build_app(m, frozen_dir: str, out_dir: str) -> str:
    """Build <SafeName>.app in out_dir around the frozen onedir at frozen_dir. Returns the .app path."""
    if sys.platform != "darwin":
        raise RuntimeError("the macOS bundle step needs macOS")
    for tool in ("swiftc", "sips", "iconutil", "codesign"):
        if shutil.which(tool) is None:
            raise RuntimeError(f"missing build tool: {tool} (install Xcode Command Line Tools)")

    safe = m.safe_name
    work = os.path.join(out_dir, "appwork")
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work, exist_ok=True)

    app = os.path.join(out_dir, f"{safe}.app")
    shutil.rmtree(app, ignore_errors=True)
    macos = os.path.join(app, "Contents", "MacOS")
    res = os.path.join(app, "Contents", "Resources")
    os.makedirs(macos)
    os.makedirs(res)

    # Info.plist
    with open(os.path.join(app, "Contents", "Info.plist"), "w", encoding="utf-8") as fh:
        fh.write(_render("Info.plist", {"@@APPNAME@@": m.name, "@@EXECNAME@@": safe,
                                        "@@BUNDLE_ID@@": m.bundle_id, "@@VERSION@@": m.version}))

    # Swift shell -> Contents/MacOS/<safe>
    shell_src = os.path.join(work, "Shell.swift")
    with open(shell_src, "w", encoding="utf-8") as fh:
        fh.write(_render("Shell.swift", {"@@APPNAME@@": m.name, "@@HEALTH@@": m.health,
                                         "@@PORT@@": m.port, "@@EXE@@": safe}))
    _run(["swiftc", "-O", "-o", os.path.join(macos, safe), shell_src])

    # Icon -> Contents/Resources/<safe>.icns
    png = _make_icon(m, work)
    _write_icns(png, work, os.path.join(res, f"{safe}.icns"))

    # Frozen runtime -> Contents/Resources/server/
    shutil.copytree(frozen_dir, os.path.join(res, "server"))

    shutil.rmtree(work, ignore_errors=True)

    # Ad-hoc sign (deep, so the nested frozen binary is covered too).
    _run(["codesign", "--force", "--deep", "--sign", "-", app],
         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return app
