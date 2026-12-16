"""Freeze a Tiffin-ready app's server into a self-contained PyInstaller onedir bundle.

A throwaway build venv is created, the app's requirements + PyInstaller are installed into it,
and PyInstaller produces dist/<SafeName>/ (the executable plus its _internal/ runtime). The
app's declared `include` dirs are bundled via --add-data (found at runtime via sys._MEIPASS)."""

import os
import subprocess
import sys


def _run(args, **kw):
    print("· " + " ".join(os.path.basename(a) if i == 0 else a for i, a in enumerate(args)), flush=True)
    subprocess.check_call(args, **kw)


def ensure_build_venv(out_dir: str) -> str:
    """Create (once) a build venv under out_dir and return its python. Installs pip+pyinstaller."""
    venv = os.path.join(out_dir, "buildvenv")
    py = os.path.join(venv, "bin", "python")
    if not os.path.isfile(py):
        _run([sys.executable, "-m", "venv", venv])
        _run([py, "-m", "pip", "install", "-q", "--upgrade", "pip"])
    return py


def freeze(m, out_dir: str):
    """Freeze manifest `m`'s app. Returns (app_dir, exe_path) for the onedir bundle."""
    out_dir = os.path.abspath(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    py = ensure_build_venv(out_dir)

    req = os.path.join(m.repo, "requirements.txt")
    if os.path.isfile(req):
        _run([py, "-m", "pip", "install", "-q", "-r", req])
    _run([py, "-m", "pip", "install", "-q", "pyinstaller"])

    dist = os.path.join(out_dir, "dist")
    work = os.path.join(out_dir, "work")
    name = m.safe_name
    entry = os.path.join(m.repo, m.entry)
    if not os.path.isfile(entry):
        raise FileNotFoundError(f"entry not found: {entry}")

    args = [py, "-m", "PyInstaller", "--onedir", "--noconfirm", "--clean",
            "--name", name, "--distpath", dist, "--workpath", work, "--specpath", work]
    for inc in m.include:
        src = os.path.join(m.repo, inc)
        if os.path.exists(src):
            args += ["--add-data", f"{src}{os.pathsep}{inc}"]
    args += [entry]
    _run(args)

    app_dir = os.path.join(dist, name)
    exe = os.path.join(app_dir, name)
    if not os.path.isfile(exe):
        raise RuntimeError(f"freeze produced no executable at {exe}")
    return app_dir, exe


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from manifest import load_manifest

    repo, out = sys.argv[1], sys.argv[2]
    mani = load_manifest(repo)
    app_dir, exe = freeze(mani, out)
    print("FROZEN:", exe, flush=True)
