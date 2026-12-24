"""Parse a repo's tiffin.toml into a Manifest. Sensible defaults so a minimal manifest works."""

import os
import tomllib
from dataclasses import dataclass, field


@dataclass
class Manifest:
    name: str                       # display name / window title
    entry: str                      # server entrypoint, relative to the repo
    repo: str                       # absolute path to the repo
    port: int = 8000                # TIFFIN_PORT the app listens on
    health: str = "/"               # endpoint that returns 200 once up
    bundle_id: str = ""             # macOS CFBundleIdentifier
    version: str = "1.0"
    accent: str = "#3b82f6"         # icon accent colour (#rrggbb)
    icon: str = ""                  # optional 1024x1024 PNG, relative to the repo
    include: list = field(default_factory=list)   # files/dirs to bundle (e.g. ["web"])
    exclude: list = field(default_factory=list)    # repo entries to never ship (Windows source build)
    keys: dict = field(default_factory=dict)       # BYO-key wizard: ENV_NAME -> label

    @property
    def safe_name(self) -> str:
        """Name with no spaces — for the executable and bundle file names."""
        return "".join(ch for ch in self.name if ch.isalnum()) or "App"


def _hex_to_rgb(s: str):
    s = (s or "").lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    try:
        return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        return (59, 130, 246)


def load_manifest(repo_dir: str) -> Manifest:
    repo_dir = os.path.abspath(repo_dir)
    path = os.path.join(repo_dir, "tiffin.toml")
    if not os.path.isfile(path):
        raise FileNotFoundError(f"no tiffin.toml in {repo_dir}")
    with open(path, "rb") as fh:
        data = tomllib.load(fh)
    app = data.get("app", {}) or {}
    name = app.get("name") or os.path.basename(repo_dir).replace("_", " ").title()
    return Manifest(
        name=name,
        entry=app.get("entry", "server.py"),
        repo=repo_dir,
        port=int(app.get("port", 8000)),
        health=app.get("health", "/"),
        bundle_id=app.get("id") or f"local.{''.join(ch for ch in name.lower() if ch.isalnum())}.app",
        version=str(app.get("version", "1.0")),
        accent=app.get("accent", "#3b82f6"),
        icon=app.get("icon", ""),
        include=list(app.get("include", []) or []),
        exclude=list(app.get("exclude", []) or []),
        keys=dict(data.get("keys", {}) or {}),
    )
