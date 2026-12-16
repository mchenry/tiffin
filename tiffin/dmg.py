"""Package the built .app for distribution: a .zip (for the curl installer, no quarantine) and a
.dmg (for the manual drag-to-Applications path), plus the generated install.sh."""

import os
import shutil
import subprocess

TEMPLATES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")


def make_zip(app_path: str, out_dir: str, safe: str) -> str:
    """Zip the .app with ditto (preserves bundle structure, resource forks, signatures)."""
    out = os.path.join(out_dir, f"{safe}.zip")
    if os.path.exists(out):
        os.remove(out)
    subprocess.check_call(["ditto", "-c", "-k", "--keepParent", app_path, out])
    return out


def make_dmg(app_path: str, out_dir: str, safe: str, volname: str) -> str:
    """Build a compressed .dmg containing the .app and an Applications shortcut."""
    stage = os.path.join(out_dir, "dmgstage")
    shutil.rmtree(stage, ignore_errors=True)
    os.makedirs(stage)
    shutil.copytree(app_path, os.path.join(stage, os.path.basename(app_path)))
    try:
        os.symlink("/Applications", os.path.join(stage, "Applications"))
    except OSError:
        pass
    out = os.path.join(out_dir, f"{safe}.dmg")
    if os.path.exists(out):
        os.remove(out)
    subprocess.check_call(["hdiutil", "create", "-volname", volname, "-srcfolder", stage,
                           "-ov", "-quiet", "-format", "UDZO", out])
    shutil.rmtree(stage, ignore_errors=True)
    return out


def write_installer(m, out_dir: str, url: str) -> str:
    """Render install.sh for the curl-based (quarantine-free) install path."""
    with open(os.path.join(TEMPLATES, "install.sh"), encoding="utf-8") as fh:
        text = fh.read()
    for k, v in {"@@APPNAME@@": m.name, "@@EXECNAME@@": m.safe_name, "@@URL@@": url}.items():
        text = text.replace(k, v)
    out = os.path.join(out_dir, "install.sh")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(text)
    os.chmod(out, 0o755)
    return out
